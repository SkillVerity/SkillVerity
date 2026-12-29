/** The most points each source can give one skill. Change the score rules here. */
export const SOURCE_POINTS = { github: 50, leetcode: 30, cv: 20 } as const;

/** A skill counts as proven from this many points out of 100. */
export const PROVEN_FROM = 50;

export const GOAL_SKILLS = {
  "Backend developer": ["Python", "REST APIs", "PostgreSQL", "Docker"],
  "Data engineer": ["Python", "PostgreSQL"],
  "Full stack developer": ["REST APIs", "PostgreSQL", "JavaScript"],
} as const;

export type Goal = keyof typeof GOAL_SKILLS;
export const GOALS = Object.keys(GOAL_SKILLS) as Goal[];
