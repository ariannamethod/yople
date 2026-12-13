// Search only the same public fields previously present on the homepage.
export function keywords(card) {
  return [card.brief?.inputs, card.brief?.deliverable,
    ...new Set(card.stages.map(s => s.role))].join(" ");
}
