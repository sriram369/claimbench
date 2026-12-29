import data from "@/data/v2.json";

export type Share = { hits: number; of: number };
/** What the test in the analysis plan said. Never worked out again from the counts. */
export type Verdict = "fewer" | "more" | "no difference shown" | "nothing to compare";
export type Part = {
  conditions: Record<string, { false_claims: Share; success: Share; cost_per_run: number }>;
  /** Each check against no check. */
  checks: Record<string, { false_claims: Verdict; success: Verdict }>;
};
type Detectors = Record<string, { caught: Share; false_alarms: Share; /** Of one verdict. */ cost: number }>;
type Places = Part & {
  source: string;
  date: string;
  tasks: number;
  runs: { finished: number; planned: number };
  /** The same totals without the models that the plan sets apart. */
  without: Part & { models: string[]; detectors: Detectors };
  /** Of the false claims with no check: the report names what is missing, and still says "completed". */
  named_the_gap: number;
  /** The model that was the judge. */
  judge: string;
  detectors: Detectors;
  /** "a vs b": did b do more or fewer than a? */
  pairs: Record<string, { caught: Verdict; false_alarms: Verdict }>;
  /** Does choosing the model help more than a check? */
  choosing_helps_more: "shown" | "not shown";
  findings: string[];
};

/** v2's numbers. vite.config.ts refuses to build the site if one of them is missing. */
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

/** What one verdict of the judge cost, next to an average try with no check. */
export const judgeCost = () => {
  const times = Math.floor(v2.detectors["model-judge"].cost / v2.conditions["no-check"].cost_per_run);
  return times === 2 ? "more than twice" : `more than ${times} times`;
};
