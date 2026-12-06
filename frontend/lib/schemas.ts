import { z } from "zod";

export const datasetSchema = z.object({ id: z.string().uuid(), original_filename: z.string(), file_format: z.string(), file_size: z.number(), row_count: z.number().nullable(), column_count: z.number().nullable(), profiling_status: z.string(), created_at: z.string() });
export const datasetListSchema = z.object({ items: z.array(datasetSchema) });
export const investigationSchema = z.object({ id: z.string().uuid(), dataset_id: z.string().uuid(), user_query: z.string(), status: z.string(), created_at: z.string() });
export const investigationResultsSchema = z.object({ investigation_id: z.string().uuid(), status: z.string(), generated_sql: z.string().nullable(), findings: z.array(z.record(z.unknown())), evidence: z.array(z.record(z.unknown())), visualizations: z.array(z.record(z.unknown())) });
export const reportSchema = z.object({ id: z.string().uuid(), investigation_id: z.string().uuid(), report_format: z.string(), status: z.string(), created_at: z.string() });
export type Dataset = z.infer<typeof datasetSchema>;
export type Investigation = z.infer<typeof investigationSchema>;
export type InvestigationResults = z.infer<typeof investigationResultsSchema>;
export type Report = z.infer<typeof reportSchema>;
