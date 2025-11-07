import app from './api/app';

const port = Number(process.env.PORT || 3000);
const server = app.listen(port, () => {
  console.log(`[BSX] REST API listening on :${port}`);
});

export default server;

