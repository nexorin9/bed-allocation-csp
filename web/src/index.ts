import express, { Application } from 'express';
import cors from 'cors';
import { createServer } from 'http';
import { WebSocketServer } from 'ws';
import { bedsRouter } from './routes/beds';
import { patientsRouter } from './routes/patients';
import { solveRouter } from './routes/solve';
import path from 'path';

const app: Application = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, '../public')));

// Routes
app.use('/api/beds', bedsRouter);
app.use('/api/patients', patientsRouter);
app.use('/api/solve', solveRouter);

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// Create HTTP server
const server = createServer(app);

// WebSocket for real-time bed status updates
const wss = new WebSocketServer({ server, path: '/ws/beds' });

const bedStatusClients: Set<any> = new Set();

// Broadcast bed status to all connected clients
const broadcastBedStatus = () => {
  // Read current bed status from data files
  const fs = require('fs');
  const bedsPath = path.join(__dirname, '../../data/test_beds.csv');
  if (fs.existsSync(bedsPath)) {
    const content = fs.readFileSync(bedsPath, 'utf-8');
    bedStatusClients.forEach(client => {
      if (client.readyState === 1) { // WebSocket.OPEN
        client.send(JSON.stringify({ type: 'bed_status', data: content, timestamp: new Date().toISOString() }));
      }
    });
  }
};

// Broadcast every 10 seconds
setInterval(broadcastBedStatus, 10000);

wss.on('connection', (ws) => {
  console.log('[WS] Client connected');
  bedStatusClients.add(ws);

  ws.on('close', () => {
    console.log('[WS] Client disconnected');
    bedStatusClients.delete(ws);
  });

  ws.on('error', (error) => {
    console.error('[WS] Error:', error);
    bedStatusClients.delete(ws);
  });
});

// Start server
server.listen(PORT, () => {
  console.log(`[Express] Server running on http://localhost:${PORT}`);
  console.log(`[Express] WebSocket available at ws://localhost:${PORT}/ws/beds`);
});

export { app, server };