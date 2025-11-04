export default {
  preset: "ts-jest",
  testEnvironment: "node",
  transform: {
    "^.+\\.tsx?$": "ts-jest",
  },
  moduleNameMapper: {
    "^(.*)\\.js$": "$1",
  },
  testMatch: ["**/test/**/*.test.ts", "**/test/**/*.js"],
};
