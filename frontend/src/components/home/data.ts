import { PROVEN_FROM } from "@/lib/scoring";

/** Every person, score and job on the homepage is a sample. */
export type Source = "github" | "quiz" | "leetcode" | "cv";

export const SKILLS = [
  {
    name: "Python",
    points: { github: 24, quiz: 33, leetcode: 11, cv: 10 },
    proof: { github: "3 repositories, newest 4 days old", quiz: "83% on 12 December", leetcode: "94 problems solved", cv: "2 projects described" },
  },
  {
    name: "REST APIs",
    points: { github: 27, quiz: 28, leetcode: 0, cv: 9 },
    proof: { github: "23 endpoints in 2 repositories", quiz: "70% on 14 December", leetcode: "No problems for this skill", cv: "1 project described" },
  },
  {
    name: "PostgreSQL",
    points: { github: 20, quiz: 26, leetcode: 7, cv: 8 },
    proof: { github: "11 migrations in 2 repositories", quiz: "65% on 20 December", leetcode: "41 SQL problems solved", cv: "1 project described" },
  },
  {
    name: "Docker",
    points: { github: 0, quiz: 0, leetcode: 0, cv: 6 },
    proof: { github: "No Docker files found", quiz: "Not taken yet", leetcode: "No problems for this skill", cv: "Named once" },
  },
];

export type Skill = (typeof SKILLS)[number];

export const scoreOf = ({ points }: Skill) => points.github + points.quiz + points.leetcode + points.cv;

export const isProven = (skillName: string) => {
  const skill = SKILLS.find((item) => item.name === skillName);
  return skill !== undefined && scoreOf(skill) >= PROVEN_FROM;
};

export const HERO_CLAIMS = [
  { claim: "Strong in Python", skill: "Python", proof: "3 repositories, quiz 83%" },
  { claim: "Built REST APIs", skill: "REST APIs", proof: "23 endpoints in 2 repositories" },
  { claim: "Used PostgreSQL", skill: "PostgreSQL", proof: "11 migrations, 41 SQL problems" },
  { claim: "Know Docker", skill: "Docker", proof: "No project found yet" },
];

export const SAME_LINE = [
  { name: "Ayesha", proof: "3 repositories, 94 problems", score: 78 },
  { name: "Hina", proof: "2 repositories, 40 problems", score: 55 },
  { name: "Usman", proof: "1 repository, 22 problems", score: 40 },
];

export const JOBS = [
  {
    title: "Junior backend developer",
    asks: ["Python", "REST APIs", "PostgreSQL", "Docker"],
    gap: "Docker",
    plan: ["Linux command line", "Images and containers", "Docker Compose", "Put a project on GitHub"],
    question: "Your container runs on your laptop but fails on the server. What do you check first?",
    answer: "I would read the container logs, then check which settings are missing.",
    improve: "Check the ports, and confirm the server runs the same image.",
  },
  {
    title: "Junior data analyst",
    asks: ["Python", "PostgreSQL", "Statistics"],
    gap: "Statistics",
    plan: ["Averages and spread", "Samples and surveys", "Testing an idea", "Put a small study on GitHub"],
    question: "Average order value went up, but most customers spent less. How can both be true?",
    answer: "A few very large orders could pull the average up.",
    improve: "Say that you would compare the median, which large orders barely move.",
  },
  {
    title: "Junior web developer",
    asks: ["REST APIs", "JavaScript", "React"],
    gap: "JavaScript",
    plan: ["Functions and arrays", "Pages and events", "Loading data from an API", "Put a small app on GitHub"],
    question: "A page shows an empty list before its data arrives. How would you fix that?",
    answer: "I would show a loading message until the request finishes.",
    improve: "Say what the user sees when the request fails.",
  },
] as const;

export const CANDIDATE_SKILLS = ["Python", "REST APIs", "PostgreSQL", "Docker"];

export const CANDIDATES = [
  { name: "Bilal Ahmed", proof: "5 repositories, 112 problems", scores: [72, 64, 70, 58], average: 66 },
  { name: "Hina Raza", proof: "4 repositories, 67 problems", scores: [55, 60, 74, 47], average: 59 },
  { name: "Ayesha Khan", proof: "4 repositories, 135 problems", scores: [78, 64, 61, 6], average: 52 },
  { name: "Usman Tariq", proof: "2 repositories, 38 problems", scores: [40, 52, 38, 30], average: 40 },
];
