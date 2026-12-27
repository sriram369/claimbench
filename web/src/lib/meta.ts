import { useEffect, useState } from "react";
import { load } from "@/lib/data";

export type Meta = {
  commit: string;
  tests: number;
  scenarios: number;
  schema_version: string;
  adrs: { path: string; title: string }[];
  research: { path: string; title: string; date: string }[];
  grader_artifacts: number;
};

export function useMeta() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => {
    load<Meta>("meta.json").then(setMeta).catch(() => setMeta(null));
  }, []);
  return meta;
}
