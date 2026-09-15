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

console.log("LOGIN_SUCCESS");
console.log("USER_ID:", auth.user.id);

const API =
  "http://127.0.0.1:8000";

const headers = {
  "Content-Type": "application/json",
  Authorization: `Bearer ${token}`,
};

const startResponse = await fetch(
  `${API}/api/practice/start`,
  {
    method: "POST",
    headers,
    body: JSON.stringify({
      category: "figure_sequence",
      difficulty: "easy",
      question_count: 5,
    }),
  }
);

const startText = await startResponse.text();

console.log("\nSTART_STATUS:", startResponse.status);
console.log("START_BODY:", startText);

if (!startResponse.ok) {
  process.exit(1);
}

let startData;

try {
  startData = JSON.parse(startText);
} catch {
  console.error("START_RESPONSE_WAS_NOT_VALID_JSON");
  process.exit(1);
}

const sessionId = startData.session_id;
const firstQuestion = startData.questions?.[0];

if (!sessionId || !firstQuestion) {
  console.error("MISSING_SESSION_OR_QUESTION");
  process.exit(1);
}

console.log("SESSION_ID:", sessionId);
console.log("QUESTION_ID:", firstQuestion.id);

const answerResponse = await fetch(
  `${API}/api/practice/${sessionId}/answer`,
  {
    method: "POST",
    headers,
    body: JSON.stringify({
      question_id: firstQuestion.id,
      answer: "A",
      time_spent_seconds: 12,
    }),
  }
);

const answerText = await answerResponse.text();

console.log("\nANSWER_STATUS:", answerResponse.status);
console.log("ANSWER_BODY:", answerText);

if (!answerResponse.ok) {
  console.error("ANSWER_REQUEST_FAILED");
  process.exit(1);
}

try {
  const answerData = JSON.parse(answerText);

  console.log(
    "\nANSWER_RESULT:",
    JSON.stringify(answerData, null, 2)
  );
} catch {
  console.error("ANSWER_RESPONSE_WAS_NOT_VALID_JSON");
  process.exit(1);
}
