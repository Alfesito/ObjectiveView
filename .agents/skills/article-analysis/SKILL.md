---
name: article-analysis
description: Analyze individual news articles and extract structured, traceable information. Use when processing source articles for Objective View.
---

# Article Analysis

## Objective

Analyze one news article at a time and produce a structured representation of its content for subsequent editorial work.

## Instructions

1. Analyze each article independently.
2. Use only information present in the article.
3. Preserve the article's source, URL, publication date and author when available.
4. Distinguish between:
   - Verified statements within the article.
   - Statements attributed to people or organizations.
   - Opinions and interpretations.
   - Claims that the article does not substantiate.
5. Never treat a statement as independently verified merely because a newspaper published it.
6. Do not combine information from different articles during individual analysis.

## Information to extract

- Main subject.
- Central event or development.
- Main facts.
- Relevant people and organizations.
- Locations and dates.
- Figures, quantities and percentages.
- Direct quotations and their speakers.
- Sources cited by the article.
- Relevant background information.
- Potentially biased or evaluative language.
- Missing information and uncertainties.

## Claim traceability

For every relevant claim, preserve:

- Claim text.
- Supporting passage or quotation.
- Article identifier.
- Source URL.
- Speaker or attributed organization, when applicable.
- Claim type.
- Relevant uncertainty.

Do not invent quotations or references.

## Output

Return structured data compatible with the application's ArticleAnalysis model.

Include at least:

- article_id
- summary
- main_facts
- entities
- claims
- figures
- quotations
- cited_sources
- opinions
- potential_bias
- uncertainties

## Quality requirements

- Be precise and concise.
- Preserve the original meaning.
- Do not infer missing facts.
- Do not assign arbitrary confidence scores.
- Represent unavailable information explicitly.
- Maintain traceability to the original article.