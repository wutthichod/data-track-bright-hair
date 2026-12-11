import "server-only";
import fs from "node:fs";
import path from "node:path";
import { DuckDBInstance } from "@duckdb/node-api";

/** metrics.duckdb is built by dashboard/pipeline/build_metrics.py (aggregates only). */
export function metricsPath(): string {
  return process.env.METRICS_DB ?? path.resolve(process.cwd(), "..", "data", "metrics.duckdb");
}

export class MissingMetricsError extends Error {
  constructor(public readonly file: string) {
    super(`metrics database not found: ${file}`);
  }
}

export type Row = Record<string, string | number | boolean | null>;
export type Query = (sql: string) => Promise<Row[]>;

/**
 * Open the metrics DB read-only for one request, run `fn`, then close.
 * Opening per request means a rebuilt file is picked up without restarting the server.
 */
export async function withMetrics<T>(fn: (q: Query) => Promise<T>): Promise<T> {
  const file = metricsPath();
  if (!fs.existsSync(file)) throw new MissingMetricsError(file);
  const instance = await DuckDBInstance.create(file, { access_mode: "READ_ONLY" });
  const conn = await instance.connect();
  try {
    const q: Query = async (sql) => {
      const reader = await conn.runAndReadAll(sql);
      return reader.getRowObjectsJson() as Row[];
    };
    return await fn(q);
  } finally {
    conn.closeSync();
    instance.closeSync();
  }
}
