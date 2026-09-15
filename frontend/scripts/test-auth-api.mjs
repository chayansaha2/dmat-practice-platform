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

function ask(question) {
  return new Promise((resolve) => {
    rl.question(question, resolve);
  });
}

const email = await ask("Supabase email: ");
const password = await ask("Supabase password: ");

rl.close();

const { data, error } =
  await supabase.auth.signInWithPassword({
    email,
    password,
  });

if (error) {
  console.error("LOGIN_FAILED:", error.message);
  process.exit(1);
}

const token = data.session?.access_token;

if (!token) {
  console.error("No access token received.");
  process.exit(1);
}

console.log("LOGIN_SUCCESS");
console.log("AUTH_USER_ID:", data.user.id);
console.log("ACCESS_TOKEN_RECEIVED: true");

const apiUrl =
  "https://miniature-bassoon-97vgjqvj7jg73rp-8000.app.github.dev";

const response = await fetch(
  `${apiUrl}/api/practice/start`,
  {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      category: "figure_sequence",
      difficulty: "easy",
      question_count: 5,
    }),
  }
);

const result = await response.json();

console.log("\nFASTAPI_STATUS:", response.status);
console.log(
  "FASTAPI_RESPONSE:",
  JSON.stringify(result, null, 2)
);
