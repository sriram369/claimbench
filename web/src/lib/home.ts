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

type ModelScores = { practice: boolean; sources: string[]; tasks: number; tries: number; rows: ModelRow[] };

/** The home page's numbers. scripts/build_site_data.py writes them from the result files. */
export const home = data as unknown as {
  models: ModelScores;
  /** The practice tasks, the first time. Null while `models` still shows them. */
  first_look: ModelScores | null;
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
