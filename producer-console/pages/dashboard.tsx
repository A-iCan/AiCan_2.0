import type { NextPage } from 'next';

const Dashboard: NextPage = () => {
  return (
    <div style={{ padding: '20px', fontFamily: 'sans-serif' }}>
      <h1>📊 AiCan Producer Dashboard</h1>
      <p>Welcome to the AiCan content production console.</p>
      <div style={{ marginTop: '20px', padding: '10px', border: '1px solid #ccc' }}>
        <h2>Quick Stats</h2>
        <p>Total revenue: Loading...</p>
        <p>Events processed: Loading...</p>
      </div>
    </div>
  );
};

export default Dashboard;
