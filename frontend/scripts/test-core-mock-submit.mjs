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

console.log("\n1. Authenticating...");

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

const API = "http://127.0.0.1:8000";


// ============================================================
// START MOCK
// ============================================================

console.log("\n2. Starting Core Mock...");

const startResponse = await fetch(
  `${API}/api/mocks/core/start`,
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({}),
  }
);

const startText = await startResponse.text();

console.log("START_STATUS:", startResponse.status);

if (!startResponse.ok) {
  console.error(startText);
  process.exit(1);
}

const mock = JSON.parse(startText);

const mockId = mock.mock_test?.id;
const questions = mock.questions ?? [];

console.log("Mock ID:", mockId);
console.log("Questions:", questions.length);
console.log("Duration:", mock.mock_test?.duration_minutes);


// ============================================================
// VERIFY MOCK
// ============================================================

if (
  !mockId ||
  questions.length !== 60
) {
  console.error("\n❌ INVALID MOCK");
  process.exit(1);
}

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


// ============================================================
// SUBMIT ZERO ANSWERS
// ============================================================

console.log("\n3. Submitting ZERO answers...");

const submitResponse = await fetch(
  `${API}/api/mocks/${mockId}/submit`,
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      answers: [],
      total_time_seconds: 0,
    }),
  }
);

const submitText = await submitResponse.text();

console.log(
  "SUBMIT_STATUS:",
  submitResponse.status
);

if (!submitResponse.ok) {
  console.error("\n❌ SUBMISSION_FAILED");
  console.error(submitText);
  process.exit(1);
}

const result = JSON.parse(submitText);


// ============================================================
// DISPLAY RESULT
// ============================================================

console.log("\n================================");
console.log("SERVER RESULT");
console.log("================================");

console.log(
  "Attempt ID:",
  result.attempt?.id
);

console.log(
  "Status:",
  result.attempt?.status
);

console.log(
  "Score:",
  result.result?.score
);

console.log(
  "Correct:",
  result.result?.correct_answers
);

console.log(
  "Incorrect:",
  result.result?.incorrect_answers
);

console.log(
  "Unanswered:",
  result.result?.unanswered_answers
);

console.log(
  "Accuracy:",
  result.result?.accuracy
);

console.log(
  "Time:",
  result.result?.total_time_seconds
);


// ============================================================
// SECTION RESULTS
// ============================================================

console.log("\n================================");
console.log("SECTION RESULTS");
console.log("================================");

for (const category of [
  "figure_sequence",
  "mathematical_equation",
  "latin_square",
]) {
  const section = result.sections?.[category];

  console.log(
    `${category}:`,
    `total=${section?.total}`,
    `correct=${section?.correct}`,
    `incorrect=${section?.incorrect}`,
    `unanswered=${section?.unanswered}`,
    `accuracy=${section?.accuracy}%`
  );
}


// ============================================================
// ANSWER-KEY LEAK TEST
// ============================================================

console.log("\n================================");
console.log("ANSWER KEY LEAK TEST");
console.log("================================");

const forbidden = [
  "correct_answer",
  "answer_data",
  "solution_data",
  "explanation",
];

let leaks = 0;

const serializedResult =
  JSON.stringify(result);

for (const field of forbidden) {
  if (serializedResult.includes(`"${field}"`)) {
    console.log("LEAK:", field);
    leaks++;
  }
}

console.log(
  "Forbidden fields found:",
  leaks
);


// ============================================================
// FINAL VALIDATION
// ============================================================

const passed =
  submitResponse.status === 200 &&
  result.attempt?.id &&
  result.attempt?.status === "completed" &&
  result.result?.total_questions === 60 &&
  result.result?.correct_answers === 0 &&
  result.result?.incorrect_answers === 0 &&
  result.result?.unanswered_answers === 60 &&
  Number(result.result?.score) === 0 &&
  result.result?.accuracy === 0 &&
  result.sections?.figure_sequence?.total === 20 &&
  result.sections?.mathematical_equation?.total === 20 &&
  result.sections?.latin_square?.total === 20 &&
  result.sections?.figure_sequence?.unanswered === 20 &&
  result.sections?.mathematical_equation?.unanswered === 20 &&
  result.sections?.latin_square?.unanswered === 20 &&
  leaks === 0;

console.log("\n================================");

if (passed) {
  console.log("✅ CORE MOCK SUBMISSION TEST: PASS");
  console.log("================================");
  console.log("\nServer-side scoring is working.");
  console.log("60 unanswered questions were correctly recorded.");
} else {
  console.log("❌ CORE MOCK SUBMISSION TEST: FAILED");
  console.log("================================");
  process.exit(1);
}
