import fs from 'node:fs';
import path from 'node:path';

export type Category =
  | 'agents'
  | 'endpoints'
  | 'routing'
  | 'tools'
  | 'quality'
  | 'ui'
  | 'infrastructure';

export interface Feature {
  slug: string;
  /** Visual grouping on the matrix page. */
  category: Category;
  name: string;
  summary: string;
  description: string;
  pm: string;
  /** supported | not_supported | partial | not_confirmed */
  support_status: 'supported' | 'not_supported' | 'partial' | 'not_confirmed';
  /** ga | preview | in_progress | not_confirmed | tbd */
  implementation_status: 'ga' | 'preview' | 'in_progress' | 'not_confirmed' | 'tbd';
  /** Optional. Status-only features (e.g. infra prerequisites) omit this. */
  test_file?: string;
  azure_docs?: string;
  /** Optional direct link to a specific sample (notebook / SDK example), NOT a repo home page. */
  sample_url?: string;
  notes?: string;
  /** null when the feature has no test_file (status-only card). */
  test_source: string | null;
}

export const CATEGORY_ORDER: Category[] = ['agents', 'endpoints', 'routing', 'tools', 'quality', 'ui', 'infrastructure'];

export const CATEGORY_LABEL: Record<Category, string> = {
  agents: 'Agents',
  endpoints: 'Direct API endpoints',
  routing: 'Routing & providers',
  tools: 'Agent tools',
  quality: 'Quality & safety',
  ui: 'Foundry UI',
  infrastructure: 'Infrastructure & publishing',
};

export const CATEGORY_DESCRIPTION: Record<Category, string> = {
  agents: 'Foundry agent runtimes and their support for gateway-routed models, including explicit BYOM exclusions.',
  endpoints: 'Direct API calls through Foundry, without an agent. Each card shows whether the endpoint accepts a BYOM model.',
  routing: 'Gateway connection types, model providers, and static or dynamic model discovery.',
  tools: 'Tools used by a Prompt Agent whose model is routed through the gateway. The tools do not take a model parameter.',
  quality: 'Evaluation, simulation, optimization, guardrails, and test datasets. Target, generator, and judge models can have different BYOM limits.',
  ui: 'Creating connections, selecting models, and listing deployments in the Foundry portal.',
  infrastructure: 'Private networking requirements, publishing options, and limits shared across features.',
};

const featuresDir = path.resolve(process.cwd(), '../features');

export function loadFeatures(): Feature[] {
  const slugs = fs
    .readdirSync(featuresDir, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !d.name.startsWith('_'))
    .map((d) => d.name)
    .sort();

  return slugs.map((slug) => {
    const dir = path.join(featuresDir, slug);
    const meta = JSON.parse(fs.readFileSync(path.join(dir, 'feature.json'), 'utf8')) as Omit<Feature, 'test_source'>;
    let test_source: string | null = null;
    if (meta.test_file) {
      test_source = fs.readFileSync(path.join(dir, meta.test_file), 'utf8');
    }
    return { ...meta, test_source };
  });
}
