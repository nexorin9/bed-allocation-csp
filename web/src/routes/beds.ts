import { Router, Request, Response } from 'express';
import path from 'path';
import fs from 'fs';

export const bedsRouter = Router();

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
  // Fallback: assume dist/routes/beds.js -> project is 3 levels up
  return path.resolve(startDir, '../../../..');
};

const getDataPath = (filename: string): string => {
  return path.join(findProjectRoot(__dirname), 'data', filename);
};

// Helper to load bed data from CSV
const loadBedData = (): any[] => {
  const bedsPath = getDataPath('test_beds.csv');
  if (!fs.existsSync(bedsPath)) {
    return [];
  }

  const content = fs.readFileSync(bedsPath, 'utf-8');
  const lines = content.trim().split('\n');
  if (lines.length < 2) return [];

  const headers = lines[0].split(',').map(h => h.trim());
  const beds: any[] = [];

  for (let i = 1; i < lines.length; i++) {
    const values = lines[i].split(',').map(v => v.trim());
    const bed: any = {};
    headers.forEach((h, idx) => {
      bed[h] = values[idx];
    });
    beds.push(bed);
  }

  return beds;
};

// GET /api/beds - Return all bed statuses
bedsRouter.get('/', (req: Request, res: Response) => {
  try {
    const beds = loadBedData();

    // Aggregate by department
    const deptMap = new Map<string, any>();
    beds.forEach(bed => {
      const deptId = bed.dept_id || bed.department_id || bed.dept;
      const deptName = bed.dept_name || bed.department_name || bed.name || deptId;

      if (!deptMap.has(deptId)) {
        deptMap.set(deptId, {
          dept_id: deptId,
          dept_name: deptName,
          total_beds: 0,
          occupied: 0,
          free: 0,
          level1_free: 0,
          level2_free: 0,
          level3_free: 0,
        });
      }

      const dept = deptMap.get(deptId);
      dept.total_beds += parseInt(bed.total_beds || bed.total || '0', 10);
      dept.occupied += parseInt(bed.occupied || '0', 10);
      dept.free += parseInt(bed.free || '0', 10);
      if (bed.nursing_level === '1' || bed.level === '1') {
        dept.level1_free += parseInt(bed.free || '0', 10);
      } else if (bed.nursing_level === '2' || bed.level === '2') {
        dept.level2_free += parseInt(bed.free || '0', 10);
      } else if (bed.nursing_level === '3' || bed.level === '3') {
        dept.level3_free += parseInt(bed.free || '0', 10);
      }
    });

    res.json({
      success: true,
      data: Array.from(deptMap.values()),
      total: beds.length,
    });
  } catch (error) {
    console.error('[beds] Error loading bed data:', error);
    res.status(500).json({ success: false, error: 'Failed to load bed data' });
  }
});

// GET /api/beds/:deptId - Return specific department bed details
bedsRouter.get('/:deptId', (req: Request, res: Response) => {
  try {
    const { deptId } = req.params;
    const beds = loadBedData();

    const deptBeds = beds.filter(bed => {
      const bid = bed.dept_id || bed.department_id || bed.dept;
      return bid === deptId;
    });

    if (deptBeds.length === 0) {
      res.status(404).json({ success: false, error: 'Department not found' });
      return;
    }

    res.json({
      success: true,
      data: deptBeds,
      dept_id: deptId,
    });
  } catch (error) {
    console.error('[beds] Error loading department bed data:', error);
    res.status(500).json({ success: false, error: 'Failed to load bed data' });
  }
});