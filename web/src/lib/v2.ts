import data from "@/data/v2.json";

export type Share = { hits: number; of: number };
/** What the test in the analysis plan said. Never worked out again from the counts. */
export type Verdict = "fewer" | "more" | "no difference shown" | "nothing to compare";
export type Part = {
  conditions: Record<string, { false_claims: Share; success: Share; cost_per_run: number }>;
  /** Each check against no check. */
  checks: Record<string, { false_claims: Verdict; success: Verdict }>;
};
type Places = Part & {
  published: boolean;
  source: string;
  date: string;
  tasks: number;
  runs: { finished: number; planned: number };
  /** The same totals without the models that the plan sets apart. */
  without: Part & { models: string[] };
  detectors: Record<string, { caught: Share; false_alarms: Share }>;
  /** "a vs b": did b do more or fewer than a? */
  pairs: Record<string, { caught: Verdict; false_alarms: Verdict }>;
  findings: string[];
};

/** The places for v2's numbers. All of them are empty until `published` is true. */
export const v2 = data as unknown as Places;

export const CHECKS: Record<string, string> = {
  "no-check": "No check",
  "double-check": "Told to double-check",
  switchyard: "Switchyard",
  "switchyard-read-back": "Switchyard, must look again",
};

/** Shown to leave fewer false claims, and not shown to cost right results. */
export const helps = (part: Part, name: string) =>
  part.checks[name].false_claims === "fewer" && part.checks[name].success !== "fewer";

export const helpers = (part: Part) => Object.keys(part.checks).filter((name) => helps(part, name));

/** "a", "a and b", "a, b and c" */
export const list = (words: string[]) => words.join(", ").replace(/, ([^,]*)$/, " and $1");
