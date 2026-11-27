import http from 'k6/http';
import { check } from 'k6';

const baseUrl = 'http://127.0.0.1:5000';

export const options = {
  scenarios: {
    mixed_traffic: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '1m', target: 50 },
        { duration: '1m', target: 50 },
        { duration: '30s', target: 0 },
      ],
      gracefulRampDown: '3s',
      gracefulStop: '3s',
    },
  },
  thresholds: {
    checks: ['rate>0.99'],
    'http_req_duration{name:GET /posts}': ['p(95)<500'],
    'http_req_duration{name:POST /posts}': ['p(95)<2000'],
  },
};

export default function () {
  if (Math.random() < 0.9) {
    const response = http.get(`${baseUrl}/posts`, {
      tags: { name: 'GET /posts' },
    });
    check(response, { 'GET /posts returns 200': (result) => result.status === 200 });
  } else {
    const response = http.post(
      `${baseUrl}/posts`,
      JSON.stringify({
        author: `user_${__VU}`,
        title: `Post ${__VU}-${__ITER}`,
        content: 'Published by k6',
      }),
      {
        headers: { 'Content-Type': 'application/json' },
        tags: { name: 'POST /posts' },
      },
    );
    check(response, { 'POST /posts returns 201': (result) => result.status === 201 });
  }
}
