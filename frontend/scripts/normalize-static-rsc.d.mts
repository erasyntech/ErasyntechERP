export type SegmentFilenameEncoder = (segmentPath: string) => string;

export interface NormalizedRscMapping {
  from: string;
  to: string;
}

export interface NormalizeStaticRscResult {
  moved: number;
  mappings: NormalizedRscMapping[];
}

export interface NormalizeStaticRscOptions {
  encoder?: SegmentFilenameEncoder;
  resolveFromDir?: string;
}

export function loadNextSegmentFilenameEncoder(
  baseDir?: string
): SegmentFilenameEncoder;

export function toFlatRscFilename(
  relativePathFromRouteDir: string,
  encoder: SegmentFilenameEncoder
): string;

export function normalizeStaticRscExports(
  outDir: string,
  options?: NormalizeStaticRscOptions
): NormalizeStaticRscResult;
