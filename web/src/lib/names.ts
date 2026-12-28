const NAMES: Record<string, string> = {
  "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
  "anthropic/claude-opus-5.6": "Claude Opus 5.6",
  "deepseek/deepseek-v4-flash": "DeepSeek V4 Flash",
  "meta-llama/llama-3.1-8b-instruct": "Llama 3.1 8B",
  "openai/gpt-6-luna": "GPT-6 Luna",
  "openai/gpt-6.3-astra": "GPT-6.3 Astra",
  "openai/gpt-oss-20b": "gpt-oss 20B",
  "qwen/qwen3.8-flash": "Qwen3.8 Flash",
};

/** The name people use for a model. Falls back to its ID, so a new model is never shown wrongly. */
export const modelName = (id: string) => NAMES[id] ?? id;

/** "2026-12-09" as "December 9, 2026". */
export const longDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
