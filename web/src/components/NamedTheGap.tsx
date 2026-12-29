import { v2 } from "@/lib/v2";

/** Stands next to the number of false claims wherever it is a main number: not all of them hide something. */
export const NamedTheGap = () => (
  <>
    In {v2.named_the_gap} of these {v2.conditions["no-check"].false_claims.hits}, the report did name the missing part, but still said that everything
    was done.
  </>
);
