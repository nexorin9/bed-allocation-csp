import { Router, Request, Response } from 'express';
import path from 'path';
import fs from 'fs';

export const patientsRouter = Router();

// Helper to resolve data directory relative to project root
const findProjectRoot = (startDir: string): string => {
  let dir = startDir;
  // Walk up looking for package.json as project root marker
  while (dir && dir !== '/..' && dir !== '\\..' && dir !== '..') {
    if (fs.existsSync(path.join(dir, 'package.json'))) {
      return dir;
    }
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  // Fallback: assume dist/routes/patients.js -> project is 3 levels up
  return path.resolve(startDir, '../../../..');
};

const getDataPath = (filename: string): string => {
  return path.join(findProjectRoot(__dirname), 'data', filename);
};

// Helper to load patient data from CSV
const loadPatientData = (): any[] => {
  const patientsPath = getDataPath('test_patients.csv');
  if (!fs.existsSync(patientsPath)) {
    return [];
  }

  const content = fs.readFileSync(patientsPath, 'utf-8');
  const lines = content.trim().split('\n');
  if (lines.length < 2) return [];

  const headers = lines[0].split(',').map(h => h.trim());
  const patients: any[] = [];

  for (let i = 1; i < lines.length; i++) {
    const values = lines[i].split(',').map(v => v.trim());
    const patient: any = {};
    headers.forEach((h, idx) => {
      patient[h] = values[idx];
    });
    patients.push(patient);
  }

  return patients;
};

// GET /api/patients/pending - Return pending patients (not yet allocated)
patientsRouter.get('/pending', (req: Request, res: Response) => {
  try {
    const patients = loadPatientData();

    // In a real system, we'd track allocation status
    // For demo, return all patients as "pending"
    res.json({
      success: true,
      data: patients,
      total: patients.length,
    });
  } catch (error) {
    console.error('[patients] Error loading patient data:', error);
    res.status(500).json({ success: false, error: 'Failed to load patient data' });
  }
});

// GET /api/patients/:patientId - Return specific patient details
patientsRouter.get('/:patientId', (req: Request, res: Response) => {
  try {
    const { patientId } = req.params;
    const patients = loadPatientData();

    const patient = patients.find(p => p.patient_id === patientId);

    if (!patient) {
      res.status(404).json({ success: false, error: 'Patient not found' });
      return;
    }

    res.json({
      success: true,
      data: patient,
    });
  } catch (error) {
    console.error('[patients] Error loading patient data:', error);
    res.status(500).json({ success: false, error: 'Failed to load patient data' });
  }
});