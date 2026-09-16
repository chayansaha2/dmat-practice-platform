import fs from "fs";

const envText = fs.readFileSync("frontend/.env.local", "utf8");

for (const line of envText.split("\n")) {
  const trimmed = line.trim();

  if (!trimmed || trimmed.startsWith("#")) continue;

  const index = trimmed.indexOf("=");

  if (index === -1) continue;

  const key = trimmed.slice(0, index);
  const value = trimmed.slice(index + 1);

  if (process.env[key] === undefined) {
    process.env[key] = value;
  }
}

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL;
const SUPABASE_KEY = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
const API_URL = process.env.NEXT_PUBLIC_API_URL;

const email = process.env.TEST_EMAIL;
const password = process.env.TEST_PASSWORD;

if (!email || !password) {
  console.error("❌ TEST_EMAIL and TEST_PASSWORD are required.");
  console.error("Run:");
  console.error("export TEST_EMAIL='your-email'");
  console.error("export TEST_PASSWORD='your-password'");
  process.exit(1);
}

console.log("1. Authenticating...");

const loginResponse = await fetch(
  `${SUPABASE_URL}/auth/v1/token?grant_type=password`,
  {
    method: "POST",
    headers: {
      apikey: SUPABASE_KEY,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email,
      password,
    }),
  }
);

const loginData = await loginResponse.json();

if (!loginResponse.ok) {
  console.error("❌ LOGIN_FAILED");
  console.error(loginData);
  process.exit(1);
}

const accessToken = loginData.access_token;

console.log("LOGIN_SUCCESS");
console.log("");
console.log("2. Loading dashboard...");

const response = await fetch(
  `${API_URL}/api/dashboard/summary`,
  {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  }
);

console.log("DASHBOARD_STATUS:", response.status);

const data = await response.json();

console.log("");
console.log("================================");
console.log("DASHBOARD RESULT");
console.log("================================");

console.log(JSON.stringify(data, null, 2));

if (!response.ok) {
  console.error("❌ Dashboard API failed.");
  process.exit(1);
}

if (!data.summary) {
  console.error("❌ Missing summary.");
  process.exit(1);
}

console.log("");
console.log("================================");
console.log("SUMMARY");
console.log("================================");

console.log("Total attempts:", data.summary.total_attempts);
console.log("Average accuracy:", data.summary.average_accuracy);
console.log("Best score:", data.summary.best_score);
console.log("Latest score:", data.summary.latest_score);

console.log("");
console.log("================================");
console.log("SECTION STATS");
console.log("================================");

for (const [key, value] of Object.entries(data.section_stats)) {
  console.log(
    `${key}: ${value.correct}/${value.total} correct, ${value.accuracy}%`
  );
}

console.log("");
console.log("================================");
console.log("DIFFICULTY STATS");
console.log("================================");

for (const [key, value] of Object.entries(data.difficulty_stats)) {
  console.log(
    `${key}: ${value.correct}/${value.total} correct, ${value.accuracy}%`
  );
}

console.log("");
console.log("================================");
console.log("✅ DASHBOARD API TEST: PASS");
console.log("================================");
