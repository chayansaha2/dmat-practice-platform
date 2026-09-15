import readline from "node:readline";
import { createClient } from "@supabase/supabase-js";

const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL,
  process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY
);

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
});

const ask = (q) =>
  new Promise((resolve) => rl.question(q, resolve));

const email = await ask("Supabase email: ");
const password = await ask("Supabase password: ");

rl.close();

const { data: auth, error } =
  await supabase.auth.signInWithPassword({
    email,
    password,
  });

if (error) {
  console.error("LOGIN_FAILED:", error.message);
  process.exit(1);
}

const token = auth.session?.access_token;

if (!token) {
  console.error("NO_ACCESS_TOKEN");
  process.exit(1);
}

console.log("LOGIN_SUCCESS");

const response = await fetch(
  "http://127.0.0.1:8000/api/mocks/core/start",
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({}),
  }
);

const text = await response.text();

console.log("HTTP_STATUS:", response.status);

if (!response.ok) {
  console.error("CORE_MOCK_FAILED");
  console.error(text);
  process.exit(1);
}

const data = JSON.parse(text);

console.log("Mock ID:", data.mock_test?.id);
console.log("Duration:", data.mock_test?.duration_minutes);
console.log("Total:", data.total_questions);

const questions = data.questions ?? [];

const counts = {};

for (const item of questions) {
  counts[item.category] =
    (counts[item.category] || 0) + 1;
}

console.log("\nCategory counts:");

for (const category of [
  "figure_sequence",
  "mathematical_equation",
  "latin_square",
]) {
  console.log(
    `${category}: ${counts[category] || 0}`
  );
}

const forbidden = [
  "correct_answer",
  "answer_data",
  "solution_data",
  "explanation",
];

let leaks = 0;

for (const item of questions) {
  const q = item.question ?? {};

  for (const field of forbidden) {
    if (field in q) {
      leaks++;
      console.log(
        "LEAK:",
        item.id,
        field
      );
    }
  }
}

console.log("\nAnswer leaks:", leaks);

console.log("\n================================");
console.log("SAFE QUESTION DATA SHAPE DEBUG");
console.log("================================");

for (const category of [
  "figure_sequence",
  "mathematical_equation",
  "latin_square",
]) {
  const item = questions.find(
    (q) => q.category === category
  );

  if (!item?.question) {
    console.log(`\n${category}: NO QUESTION FOUND`);
    continue;
  }

  const q = item.question;

  console.log(`\n--- ${category} ---`);
  console.log("question keys:", Object.keys(q));
  console.log(
    "question_data:",
    JSON.stringify(q.question_data, null, 2)
  );
  console.log(
    "options:",
    JSON.stringify(q.options, null, 2)
  );
}


const pass =
  response.status === 200 &&
  data.total_questions === 60 &&
  data.mock_test?.duration_minutes === 75 &&
  questions.length === 60 &&
  counts.figure_sequence === 20 &&
  counts.mathematical_equation === 20 &&
  counts.latin_square === 20 &&
  leaks === 0;

if (pass) {
  console.log("\n================================");
  console.log("✅ CORE MOCK API TEST: PASS");
  console.log("================================");
} else {
  console.log("\n================================");
  console.log("❌ CORE MOCK API TEST: FAILED");
  console.log("================================");
  process.exit(1);
}
