import data from "@/data/v2.json";

export type Share = { hits: number; of: number };
type Places = {
  published: boolean;
  source: string;
  runs: { finished: number; planned: number };
  conditions: Record<string, { false_claims: Share; success: Share }>;
  detectors: Record<string, { caught: Share; false_alarms: Share }>;
  findings: string[];
};

/** The places for v2's numbers. All of them are empty until `published` is true. */
export const v2 = data as unknown as Places;
