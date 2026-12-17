// Сценарій навантаження: "мало записів, багато читань"
// Один віртуальний користувач у циклі: 1 запис + 9 читань
import http from "k6/http";
import { check, sleep } from "k6";

const BASE = __ENV.BASE_URL;            // адреса балансувальника
const N = Number(__ENV.VUS || 40);      // кількість користувачів на сталому навантаженні

export const options = {
  scenarios: {
    users: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "2m", target: N },  // наростання від 0 до N
        { duration: "5m", target: N },  // стале навантаження
        { duration: "2m", target: 0 },  // спад до 0
      ],
      gracefulRampDown: "10s",
    },
  },
  summaryTrendStats: ["avg", "p(50)", "p(95)", "p(99)", "max"],
};

const headers = { "Content-Type": "application/json" };

// перед тестом створюємо одного автора, від імені якого пишемо пости
export function setup() {
  const email = `k6-${Date.now()}@test.com`;
  const res = http.post(`${BASE}/authors`, JSON.stringify({ name: "k6", email }), { headers });
  return { authorId: res.json("id") };
}

export default function (data) {
  // 1 запис: створюємо пост
  const created = http.post(
    `${BASE}/posts`,
    JSON.stringify({ title: `k6 post ${__VU}-${__ITER}`, body: "load test", author_id: data.authorId }),
    { headers, tags: { name: "POST /posts" } },
  );
  check(created, { "post created 201": (r) => r.status === 201 });
  const postId = created.status === 201 ? created.json("id") : 1;
  sleep(0.3);

  // 9 читань
  for (let i = 0; i < 6; i++) {
    const r = http.get(`${BASE}/posts?limit=20`, { tags: { name: "GET /posts" } });
    check(r, { "list 200": (x) => x.status === 200 });
    sleep(0.3);
  }
  const one = http.get(`${BASE}/posts/${postId}`, { tags: { name: "GET /posts/{id}" } });
  check(one, { "new post 200": (x) => x.status === 200 });
  sleep(0.3);
  const author = http.get(`${BASE}/authors/${data.authorId}`, { tags: { name: "GET /authors/{id}" } });
  check(author, { "author 200": (x) => x.status === 200 });
  sleep(0.3);
  http.get(`${BASE}/posts?limit=20`, { tags: { name: "GET /posts" } });

  sleep(1);
}