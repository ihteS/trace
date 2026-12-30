import { z } from "zod";

export const datasetSchema = z.object({
  id: z.string().uuid(), original_filename: z.string(), file_format: z.string(),
  file_size: z.number(), row_count: z.number().nullable(), column_count: z.number().nullable(),
  profiling_status: z.string(), created_at: z.string(),
});
export const datasetListSchema = z.object({ items: z.array(datasetSchema) });
const columnSchema = z.object({
  name: z.string(), dtype: z.enum(["number", "text", "empty"]), missing: z.number(),
  minimum: z.string().nullable(), maximum: z.string().nullable(),
  total: z.string().nullable(), mean: z.string().nullable(),
});
export const profileSchema = z.object({
  dataset_id: z.string().uuid(), status: z.string(),
  schema_metadata: z.object({ row_count: z.number(), columns: z.array(columnSchema), sha256: z.string().nullable() }).nullable(),
  row_count: z.number().nullable(), column_count: z.number().nullable(),
});
export const investigationSchema = z.object({
  id: z.string().uuid(), dataset_id: z.string().uuid(), user_query: z.string(),
  parent_id: z.string().uuid().nullish(),
  status: z.string(), created_at: z.string(),
});
export const investigationListSchema = z.object({ items: z.array(investigationSchema) });
const metricSchema = z.enum(["sum", "mean", "median", "min", "max", "rows", "count", "unique", "missing", "columns"]);
const conditionSchema = z.object({
  column: z.string(), operator: z.enum(["eq", "ne", "gt", "ge", "lt", "le"]), value: z.string(),
});
const analysisSchema = z.object({
  plan: z.object({
    metric: metricSchema,
    column: z.string().nullable(), group: z.string().nullable(),
    measures: z.array(z.object({metric: metricSchema, column: z.string().nullable()})).min(1).max(4),
    condition: conditionSchema.nullable(),
    filters: z.array(conditionSchema).max(8), filter_mode: z.enum(["all", "any"]),
    direction: z.enum(["asc", "desc"]), limit: z.number().int().min(1).max(20), planner: z.string(),
  }),
  sha256: z.string(), dataset_rows: z.number(), matched_rows: z.number(), group_count: z.number(),
});
const findingSchema = z.object({ claim: z.string(), evidence_ids: z.array(z.string()).min(1) });
export const investigationResultsSchema = z.object({
  analysis: analysisSchema.nullable(),
  investigation_id: z.string().uuid(), status: z.string(), generated_sql: z.string().nullable(),
  reply_model: z.string().nullish(), follow_up: z.string().nullish(),
  findings: z.array(findingSchema),
  evidence: z.array(z.object({
    id: z.string(), source: z.string(), column: z.string().nullable(), metric: z.string(),
    value: z.string(), rows: z.number(), missing: z.number(),
    measure_index: z.number().int().min(0).max(3),
    group_value: z.string().nullable(), record_numbers: z.array(z.number()),
  })),
  visualizations: z.array(z.object({
    kind: z.enum(["groups", "comparison", "coverage"]), evidence_ids: z.array(z.string()).min(1).max(20),
  })),
});
export const conversationSchema = z.object({
  turns: z.array(investigationSchema.extend({ findings: z.array(findingSchema) })).min(1),
  results: investigationResultsSchema,
});
export type Conversation = z.infer<typeof conversationSchema>;
export const reportSchema = z.object({ id: z.string().uuid(), investigation_id: z.string().uuid(), report_format: z.string(), status: z.string(), created_at: z.string() });
export type Dataset = z.infer<typeof datasetSchema>;
export type Column = z.infer<typeof columnSchema>;
export type Investigation = z.infer<typeof investigationSchema>;
export type InvestigationResults = z.infer<typeof investigationResultsSchema>;
export type Report = z.infer<typeof reportSchema>;
