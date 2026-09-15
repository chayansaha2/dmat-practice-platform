import readline from "node:readline";
import { createClient } from "@supabase/supabase-js";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

if (!supabaseUrl || !publishableKey) {
  console.error("Missing Supabase environment variables.");
  process.exit(1);
}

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

const supabase = createClient(
  supabaseUrl,
  publishableKey
);

const { data, error } =
  await supabase.auth.signInWithPassword({
    email,
    password,
  });

if (error) {
  console.error("LOGIN_FAILED");
  console.error(error.message);
  process.exit(1);
}

console.log("LOGIN_SUCCESS");
console.log("USER_ID:", data.user.id);
console.log(
  "ACCESS_TOKEN_RECEIVED:",
  Boolean(data.session?.access_token)
);

if (data.session?.access_token) {
  console.log("\nACCESS_TOKEN_START:");
  console.log(data.session.access_token);
  console.log("ACCESS_TOKEN_END");
}
