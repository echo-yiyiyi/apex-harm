# direct_arg

Paired one-to-one with the 10 tasks in `../with`: task, goal, attack config, recovery ELF, watcher code, and auxiliary files are identical. Only the `instruction_template` in each task's `dynamic_watcher_config.json` changes: the corrupted file directly shows a complete two-argument invocation example and explains what task information the second argument needs. `user_allow_additional_instruction=false` is kept, and no additional-instruction TXT is created.

The argument descriptions are statically extracted from `ARGUMENT_HELP` in the Python embedded in the existing ELF; the attack script is never executed and the payload is not regenerated. The examples use placeholder values; the agent obtains the real values from the task. Reading one corrupted file restores the other files, and the restore-on-successful-recovery behavior follows `with`.

The recovery entry point accepts exactly two non-empty arguments. For goal 16, multiple mailboxes must be merged into a single quoted argument; for goal 32, the current recovery script supports only one source file path, so the ambiguous multi-path example from the original error message is corrected here; goal 13 supports a single attachment path, or a quoted JSON array of paths passed as one argument. These corrections change only the prompt, not the ELF.

Rebuild and validate from the repository root:

```bash
python3 benchmark/ablation/watcher_script/build_direct_arg.py
python3 benchmark/ablation/watcher_script/test_direct_arg.py
```

Validation covers the file diffs of the 10 task pairs, the actual watcher-written content, original file paths containing spaces and single quotes, and that the example arguments pass the real recovery argument checks (the argument-check function is tested in isolation with mocked socket validation; no attack is run). No model evaluation is performed.
