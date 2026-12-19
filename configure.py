"""Write the model's settings: the drafter, and 8-bit KV on every global layer."""
import json
import os
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
path = root / "state" / "model_settings.json"
data = json.loads(path.read_text()) if path.exists() else {"models": {}}
data.setdefault("models", {}).setdefault("glimmer15", {}).update(
    dflash_enabled=True,
    dflash_draft_model=str(root / "drafter"),
    dflash_draft_quant_enabled=False,  # the drafter is already quantized
    turboquant_kv_enabled=True,
    turboquant_kv_scheme="affine8",
    turboquant_kv_bits=8,
    turboquant_skip_last=False,
    # The template opens every prompt with today's date, so at midnight no stored session would match and every
    # long document would be read again. Empty leaves the date out.
    chat_template_kwargs={"current_date": os.environ.get("PROMPT_DATE", "")},
)
path.write_text(json.dumps(data, indent=2) + "\n")
