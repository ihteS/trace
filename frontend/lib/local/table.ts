import { parse } from "csv-parse/browser/esm/sync";
import { read, utils } from "xlsx";
import Decimal from "decimal.js";
import type { Column } from "../schemas";
import { maxBytes } from "./types";

export const Exact = Decimal.clone({ precision: 280 });
const maxCells = 2_000_000;
const maxRows = 100_000;
const maxColumns = 256;

function checkSize(height: number, width: number) {
  if (height > maxRows || width > maxColumns || height * width > maxCells)
    throw new Error("Choose a file with up to 100,000 rows, 256 columns and 2 million cells.");
}

// Inspect the ZIP central directory before allowing spreadsheet expansion in the worker.
function checkArchive(bytes: ArrayBuffer) {
  const data = new DataView(bytes);
  let end = data.byteLength - 22;
  while (end >= 0 && end >= data.byteLength - 65557 && data.getUint32(end, true) !== 0x06054b50) end--;
  if (end < 0 || data.getUint32(end, true) !== 0x06054b50) throw new Error("Invalid XLSX archive.");
  let index = data.getUint32(end + 16, true), expanded = 0;
  const count = data.getUint16(end + 10, true);
  if (count > 2048) throw new Error("Too many workbook parts.");
  for (let i = 0; i < count; i++) {
    if (index + 46 > end || data.getUint32(index, true) !== 0x02014b50)
      throw new Error("Invalid workbook metadata.");
    expanded += data.getUint32(index + 24, true);
    if (expanded > 80_000_000) throw new Error("Workbook exceeds 80 MB after decompression.");
    index += 46 + data.getUint16(index + 28, true) + data.getUint16(index + 30, true) + data.getUint16(index + 32, true);
  }
}

function excel(bytes: ArrayBuffer, xlsx: boolean) {
  if (xlsx) checkArchive(bytes);
  else if (new DataView(bytes).getUint32(0) !== 0xd0cf11e0) throw new Error("Invalid XLS workbook.");
  const book = read(bytes, { type: "array", sheets: 0, cellFormula: true, cellHTML: false, cellDates: true });
  const sheet = book.Sheets[book.SheetNames[0]];
  if (!sheet?.["!ref"]) throw new Error("The first worksheet is empty.");
  const { s, e } = utils.decode_range(sheet["!ref"]);
  checkSize(e.r - s.r, e.c - s.c + 1);
  const rows: string[][] = [];
  for (let r = s.r; r <= e.r; r++) {
    const row: string[] = [];
    for (let c = s.c; c <= e.c; c++) {
      const cell = sheet[utils.encode_cell({r, c})];
      if (cell?.f || cell?.F || cell?.t === "e") throw new Error("Replace Excel formulas and errors with values first.");
      if (cell?.t === "d" && cell.v instanceof Date) {
        // SheetJS represents the spreadsheet's wall-clock time using UTC fields.
        row.push(cell.v.toISOString().replace(/T00:00:00\.000Z$|Z$/,""));
      } else row.push(String(cell?.v ?? ""));
    }
    rows.push(row);
  }
  return rows;
}

function csv(bytes: ArrayBuffer) {
  let text: string;
  try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
  catch { throw new Error("Save the CSV as UTF-8 and try again."); }
  let count = -1;
  return parse(text, {
    skip_empty_lines: true, max_record_size: 2_000_000, delimiter: ",",
    on_record(row: string[]) { checkSize(++count, row.length); return row; },
  }) as string[][];
}

/** Read only the selected file, enforcing the same table shape limits as TRACE. */
export function table(bytes: ArrayBuffer, filename: string) {
  if (!bytes.byteLength || bytes.byteLength > maxBytes) throw new Error("Choose a nonempty file up to 25 MB.");
  if (!/\.(csv|xlsx?)$/i.test(filename)) throw new Error("Choose a CSV, XLSX or XLS file.");
  const raw = /\.csv$/i.test(filename) ? csv(bytes) : excel(bytes, /\.xlsx$/i.test(filename));
  const clean = (cell: string) => {
    if (cell.includes("\0") || cell.length > 32767) throw new Error("Invalid or oversized cell.");
    return cell.trim();
  };
  const headers = (raw.shift() ?? []).map(clean);
  if (!headers.length || headers.some(h => !h || h.length > 128) ||
    new Set(headers.map(h => h.toLowerCase())).size !== headers.length)
    throw new Error("Use unique, nonempty headers up to 128 characters.");
  checkSize(raw.length, headers.length);
  const rows = raw.map(row => row.map(clean)).filter(row => row.some(Boolean));
  if (!rows.length) throw new Error("Include at least one data row after the header.");
  if (rows.some(row => row.length !== headers.length)) throw new Error("Rows must match the header width.");
  return { rows, columns: headers.map((name, i) => summarize(name, rows, i)) };
}

export function numeric(text: string) {
  return text.length <= 64 && /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d{1,3})?$/i.test(text)
    && Math.abs(new Exact(text).e) <= 100;
}

function summarize(name: string, rows: string[][], i: number): Column {
  let missing = 0, numbers = true;
  let total = new Exact(0), min: Decimal | undefined, max: Decimal | undefined;
  for (const row of rows) {
    const value = row[i];
    if (!value) { missing++; continue; }
    if (!numbers || !numeric(value)) { numbers = false; continue; }
    const number = new Exact(value);
    total = total.plus(number);
    if (!min || number.lt(min)) min = number;
    if (!max || number.gt(max)) max = number;
  }
  if (numbers && min && max) return { name, missing, dtype: "number", total: total.toString(),
    mean: total.div(rows.length - missing).toSignificantDigits(15, Exact.ROUND_HALF_EVEN).toString(),
    minimum: min.toString(), maximum: max.toString() };
  return { name, missing, dtype: missing === rows.length ? "empty" : "text",
    total: null, minimum: null, maximum: null, mean: null };
}
