# Prompt records

Store prompts here when they are part of a reproducible benchmark, experiment, published method, or
material product decision. Preserve exact wording when safe and useful.

Each prompt record must include:

- A stable record ID and date
- Author or originating terminal
- Purpose and task ID
- Exact prompt text, or a clearly labelled redaction
- Model/adapter and configuration when used experimentally
- Related scenario, run, trace, evaluation result, and commit SHA
- Outcome and known limitations

Operational worker prompts are first captured exactly in the private `.team/` coordination directory.
Publish a sanitized copy here when it contributes to reproducibility or research methodology.
