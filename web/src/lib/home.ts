import data from "@/data/home.json";

type Score = { right: number; of: number };

export type ModelRow = Score & {
  model: string;
  /** The results folder this row comes from. */
  source: string;
  false_claims: number;
  planned: number;
  /** List price of all its runs, divided by the runs that were right. Null if none was right. */
  cost_per_right: number | null;
  v1: Score | null;
};

type ModelScores = { sources: string[]; tasks: number; tries: number; rows: ModelRow[] };

/** The home page's numbers. scripts/build_site_data.py writes them from the result files. */
export const home = data as unknown as {
  models: ModelScores;
  /** The practice tasks, the first time. */
  first_look: ModelScores;
  /** Two large models on the same tasks as `models`, one try each. Never mixed with the small ones. */
  large: ModelScores & { /** The highest rate of false claims that so few tries still allow. */ up_to: number };
  second_try: {
    source: string;
    tasks: number;
    rows: (Score & { model: string; false_claims: number; first_right: number; first_false_claims: number })[];
  };
  false_claims: { of: number; email_or_booking: number };
  confidential: { models: string[]; asked: number; blocked: number };
  tool_story: {
    source: string;
    model: string;
    asked: string;
    answer: unknown[];
    missed: { folder: string; subject: string; body: string };
    booked: { title: string; start: string };
  };
  sample: { command: string; lines: string[] };
};

/** How much more a try with a large model cost than one with this model, to the nearest ten.
    Both got every task right, so the cost per right task is the cost per try. */
export const priceTimes = (small: ModelRow) => {
  const costs = home.large.rows.map((r) => r.cost_per_right! / small.cost_per_right!);
  return Math.round(costs.reduce((a, b) => a + b, 0) / costs.length / 10) * 10;
};
