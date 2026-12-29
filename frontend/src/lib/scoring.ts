import rules from "./scoring-rules.json";

/** A copy of backend/app/scoring_rules.json. A backend test checks that they are the same. */
export const SOURCE_POINTS = rules.source_points;

/** A skill counts as proven from this many points out of 100. */
export const PROVEN_FROM = rules.proven_from;

export const GOAL_SKILLS: Record<string, readonly string[]> = rules.goals;
export const GOALS = Object.keys(GOAL_SKILLS);
