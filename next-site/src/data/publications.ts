export interface PublicationCategory {
  name: string;
  count: number;
  description: string;
  href: string;
  dateRange: string;
}

export const PUBLICATION_CATEGORIES: PublicationCategory[] = [
  {
    name: 'The AI Realist (Industry Perspectives)',
    count: 110,
    description: 'Practical AI analysis for builders, operators, and investors. Published on The AI Realist newsletter.',
    href: '/blog/industry-perspectives/',
    dateRange: '2021 - Present',
  },
  {
    name: 'Arcee AI',
    count: 16,
    description: 'Technical articles as VP & Chief Evangelist at Arcee AI.',
    href: '/blog-posts/arcee',
    dateRange: '2024 - November 2025',
  },
  {
    name: 'Hugging Face',
    count: 23,
    description: 'Articles on the HF blog as Chief Evangelist.',
    href: '/blog-posts/huggingface',
    dateRange: '2021 - 2024',
  },
  {
    name: 'AWS Blog Posts',
    count: 68,
    description: 'Technical articles on AWS blogs.',
    href: '/blog-posts/aws',
    dateRange: '2015 - 2021',
  },
  {
    name: 'AWS Medium Posts',
    count: 182,
    description: 'Technical articles on Medium during AWS tenure.',
    href: '/blog-posts/aws-medium',
    dateRange: '2015 - 2021',
  },
  {
    name: 'Medium Articles',
    count: 19,
    description: 'Personal technical deep-dives on machine learning and cloud computing.',
    href: '/blog-posts/medium',
    dateRange: '2017 - 2021',
  },
  {
    name: 'Solfird AI Blog',
    count: 5,
    description: 'Technical posts on open models from the Solfird AI lab blog. Links to solfird.ai.',
    href: '/blog-posts/solfird',
    dateRange: 'November 2026 - Present',
  },
  {
    name: 'Legacy Blog Posts',
    count: 90,
    description: 'Pre-AWS technical articles archive.',
    href: '/blog-posts/legacy',
    dateRange: '2008 - 2016',
  },
];

export const TOTAL_ARTICLES = 513;
