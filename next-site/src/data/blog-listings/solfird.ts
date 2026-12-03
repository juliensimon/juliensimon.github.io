import type { BlogPost } from '@/components/ui/BlogListingPage';

// Written by scripts/sync_solfird.py from https://solfird.ai/feed.xml. Links only: nothing here is a copy.
export const SOLFIRD_POSTS: BlogPost[] = [
  // 2026
  { title: 'Amazon Ergo architecture: what the checkpoint shows', href: 'https://solfird.ai/blog/amazon-ergo-architecture/', date: 'December 3, 2026', description: 'We read the tensor shapes of Amazon\'s Ergo and compared how three serving stacks place its experts and its cache on hardware. Ergo has DeepSeek-V3\'s expert counts with two matrices per expert, and a long-context cache about as large as DeepSeek-V3\'s.' },
  { title: 'A mixture-of-experts model can drop 90% of its experts, until it has to write', href: 'https://solfird.ai/blog/moe-series-three-ways/', date: 'November 29, 2026', description: 'On a short list of its experts, a mixture-of-experts model still classifies as well as the full model, and fails at summaries. Three reports tried three ways around that wall.' },
  { title: 'Can a local model review a real codebase?', href: 'https://solfird.ai/blog/local-model-code-review/', date: 'November 12, 2026', description: 'A compressed open model on a laptop reviewed a hands-on fine-tuning tutorial next to Claude Sonnet 5.5. It found 84% of the real defects, against 39%, and took 6.9 hours, against 17 minutes.' },
  { title: 'A coding model under 2 bits per weight, one laptop, eight tests', href: 'https://solfird.ai/blog/2bit-coder-on-a-laptop/', date: 'November 11, 2026', description: 'A coding agent and a model compressed to under 2 bits per weight build a small feature against tests, first on a rented GPU, then on a Mac. What passed, how fast, and what it took.' },
  { title: 'Saluki 27B: the size cut and the tool-calling gain live in different tensors', href: 'https://solfird.ai/blog/saluki-27b-what-changed/', date: 'November 8, 2026', description: 'Underdog\'s Saluki is half a gigabyte smaller than the file it came from. It calls tools better and talks worse. We compared the two tensor by tensor to find where each effect sits.' },
];
