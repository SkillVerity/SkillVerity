import type { Student } from "./api";

export type StepId = "github" | "cv" | "leetcode";

type Step = {
  id: StepId;
  /** A profile is complete without the later steps, but the evaluation waits for them. */
  neededFor: "profile" | "evaluation";
  isDone: (student: Student) => boolean;
};

/**
 * The steps on the student profile page, in the order they are shown.
 * Move a line to change the order. The API decides when a profile is complete (students.py).
 */
export const PROFILE_STEPS: Step[] = [
  { id: "github", neededFor: "profile", isDone: (student) => student.github_username !== null },
  { id: "cv", neededFor: "profile", isDone: (student) => student.cv !== null },
  { id: "leetcode", neededFor: "evaluation", isDone: (student) => student.leetcode_username !== null },
];
