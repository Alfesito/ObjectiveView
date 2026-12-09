---
name: news-writing
description: Write high-quality Spanish journalistic articles from individual article analyses and human-reviewed evidence. Use when generating or revising Objective View news articles.
---

# News Writing

## Objective

Produce a coherent, accurate and readable news article from multiple source articles and their human-reviewed evidence.

The result must have a natural, professional journalistic style.

## Inputs

- ArticleAnalysis records.
- Original source references.
- Editorial parameters configured by the user.

## Editorial principles

### Accuracy

- Use the available source material.
- Do not invent facts, quotations, figures or context.
- Preserve the meaning of attributed statements.
- Do not present an allegation as an established fact.
- Do not present an unverified claim as confirmed.

### Neutrality

- Avoid sensationalism.
- Avoid emotionally charged language unless it is part of an attributed quotation.
- Do not introduce personal opinions.
- Represent relevant perspectives fairly.
- Do not create artificial balance when the evidence does not support it.

### Source attribution

- Attribute statements to their actual sources.
- Preserve relevant differences between publications.
- Do not imply that multiple articles independently confirm a fact when they reproduce the same original source.
- Do not cite a source for information it does not contain.

### Writing style

- Write in natural Spanish.
- Prefer clear and precise sentences.
- Avoid repetitive paragraph structures.
- Avoid generic introductions and conclusions.
- Use transitions that improve readability.
- Avoid unnecessary adjectives and filler expressions.
- Prioritize relevant information.

The article should read like professional journalism, not like a generic AI-generated summary.

## Handling disagreements

When sources disagree:

1. Identify the disagreement.
2. Check whether relevant contradictions or uncertainties are reported.
3. If unresolved, preserve the uncertainty.
4. Do not arbitrarily select one version.

## Article structure

Generate:

1. Headline.
2. Lead paragraph.
3. Body with a logical information hierarchy.
4. Relevant context.
5. Source references.
6. Uncertainties or unresolved discrepancies, when relevant.

Adapt the length to the user's configured parameters.

## Output

Return a structured NewsDraft containing:

- headline
- lead
- body
- source_references
- claim_references
- unresolved_uncertainties
- editorial_metadata

## Final validation

Before returning the draft:

- Check every factual statement against its supporting evidence.
- Check names, dates and figures.
- Verify that quotations are attributed correctly.
- Ensure that uncertainty is not hidden.
- Ensure the article does not introduce unsupported information.