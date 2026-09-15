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

function ask(q) {
  return new Promise((resolve) => rl.question(q, resolve));
}

const email = await ask("Supabase email: ");
const password = await ask("Supabase password: ");
rl.close();

const { data: auth, error: loginError } =
  await supabase.auth.signInWithPassword({
    email,
    password,
  });

if (loginError) {
  console.error("LOGIN_FAILED:", loginError.message);
  process.exit(1);
}

const token = auth.session?.access_token;

if (!token) {
  console.error("NO_ACCESS_TOKEN");
  process.exit(1);
}

const API = "http://127.0.0.1:8000";
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

const headers = {
  "Content-Type": "application/json",
  Authorization: `Bearer ${token}`,
};

console.log("\nCreating Core Mock...");

const startResponse = await fetch(
  `${API}/api/mocks/core/start`,
  {
    method: "POST",
    headers,
    body: JSON.stringify({}),
  }
);

const startText = await startResponse.text();

console.log("START_STATUS:", startResponse.status);

if (!startResponse.ok) {
  console.error("START_BODY:", startText);
  process.exit(1);
}

const startData = JSON.parse(startText);

const mockId = startData.mock_test?.id;

if (!mockId) {
  console.error("NO_MOCK_ID");
  process.exit(1);
}

console.log("Mock ID:", mockId);
console.log("Created questions:", startData.total_questions);

console.log("\nRetrieving saved mock...");

const getResponse = await fetch(
  `${API}/api/mocks/${mockId}`,
  {
    method: "GET",
    headers,
  }
);

const getText = await getResponse.text();

console.log("GET_STATUS:", getResponse.status);

if (!getResponse.ok) {
  console.error("GET_BODY:", getText);
  process.exit(1);
}

const data = JSON.parse(getText);

const questions = data.questions || [];
const sections = data.sections || [];

console.log("Retrieved questions:", questions.length);

console.log("\n--- CATEGORY COUNTS ---");

const counts = {};

for (const item of questions) {
  counts[item.category] =
    (counts[item.category] || 0) + 1;
}

for (const [category, count] of Object.entries(counts)) {
  console.log(`${category}: ${count}`);
}

console.log("\n--- SECTION COUNTS ---");

for (const section of sections) {
  console.log(
    `${section.category}: ${section.count} questions, ${section.duration_minutes} minutes`
  );
}

console.log("\n--- ANSWER PROTECTION ---");

const forbidden = new Set([
  "correct_answer",
  "answer_data",
  "solution_data",
  "explanation",
]);

let answerLeaks = 0;

for (const item of questions) {
  const question = item.question || {};

  for (const key of forbidden) {
    if (key in question) {
      answerLeaks++;
      console.log(
        `LEAK: ${item.id} -> ${key}`
      );
    }
  }
}

console.log("Answer leaks:", answerLeaks);

console.log("\n--- ORDER CHECK ---");

const orders = questions.map(
  (q) => q.question_order
);

const sequential =
  orders.length === 60 &&
  orders.every(
    (value, index) => value === index + 1
  );

console.log(
  "Question order 1-60:",
  sequential ? "PASS" : "FAIL"
);

console.log("\n--- FINAL CHECK ---");

const correctCounts =
  counts.figure_sequence === 20 &&
  counts.mathematical_equation === 20 &&
  counts.latin_square === 20;

const correctTotal =
  questions.length === 60;

const correctDuration =
  data.mock_test?.duration_minutes === 75;

const noLeaks =
  answerLeaks === 0;

if (
  correctCounts &&
  correctTotal &&
  correctDuration &&
  noLeaks &&
  sequential
) {
  console.log("\n================================");
  console.log("✅ CORE MOCK RETRIEVAL TEST: PASS");
  console.log("================================");
  process.exit(0);
}

console.log("\n================================");
console.log("❌ CORE MOCK RETRIEVAL TEST: FAIL");
console.log("================================");
process.exit(1);
