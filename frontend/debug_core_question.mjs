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

const data = await response.json();

const figure = data.questions?.find(
  (item) => item.category === "figure_sequence"
);

console.log("\n================================");
console.log("FIGURE QUESTION DEBUG");
console.log("================================");

console.log("Question ID:", figure?.id);

console.log("\nquestion_data type:");
console.log(typeof figure?.question?.question_data);

console.log("\nquestion_data keys:");
console.log(
  Object.keys(figure?.question?.question_data || {})
);

console.log("\nquestion_data:");
console.log(
  JSON.stringify(figure?.question?.question_data, null, 2)
);

console.log("\noptions type:");
console.log(typeof figure?.question?.options);

console.log("\noptions:");
console.log(
  JSON.stringify(figure?.question?.options, null, 2)
);

console.log("\n================================");
