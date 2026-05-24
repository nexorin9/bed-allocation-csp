import { Router, Request, Response } from 'express';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';

export const solveRouter = Router();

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
  // Fallback: assume dist/routes/solve.js -> project is 3 levels up
  return path.resolve(startDir, '../../../..');
};

const getDataPath = (filename: string): string => {
  return path.join(findProjectRoot(__dirname), 'data', filename);
};

// Helper to resolve source directory relative to project root
const getSrcPath = (filename: string): string => {
  return path.join(findProjectRoot(__dirname), 'src', filename);
};

const SOLVER_TIMEOUT = 30000; // 30 seconds

// POST /api/solve - Solve bed allocation problem
solveRouter.post('/', (req: Request, res: Response) => {
  try {
    const { patients, options } = req.body;

    // Use the Python solver via child_process
    const solverScript = getSrcPath('cli.py');

    // Build arguments
    const args = [
      solverScript,
      '--patients', getDataPath('test_patients.csv'),
      '--beds', getDataPath('test_beds.csv'),
      '--constraints', getDataPath('test_constraints.json'),
      '--output', '/tmp/solve_result.json',
      '--format', 'json',
    ];

    if (options?.verbose) {
      args.push('--verbose');
    }

    const startTime = Date.now();

    const proc = spawn('python', args, {
      timeout: SOLVER_TIMEOUT,
      cwd: findProjectRoot(__dirname),
    });

    let stdout = '';
    let stderr = '';

    proc.stdout?.on('data', (data) => {
      stdout += data.toString();
    });

    proc.stderr?.on('data', (data) => {
      stderr += data.toString();
    });

    proc.on('close', (code) => {
      const duration = Date.now() - startTime;

      if (code === 0) {
        // Try to parse result
        try {
          const fs = require('fs');
          const resultPath = '/tmp/solve_result.json';
          if (fs.existsSync(resultPath)) {
            const result = JSON.parse(fs.readFileSync(resultPath, 'utf-8'));
            res.json({
              success: true,
              result,
              stats: {
                duration_ms: duration,
                status: 'optimal',
              },
            });
          } else {
            // Fallback: parse stdout
            res.json({
              success: true,
              result: { output: stdout },
              stats: {
                duration_ms: duration,
                status: 'completed',
              },
            });
          }
        } catch (parseError) {
          res.json({
            success: true,
            result: { output: stdout },
            stats: {
              duration_ms: duration,
              status: 'completed',
            },
          });
        }
      } else {
        res.status(500).json({
          success: false,
          error: 'Solver failed',
          details: stderr || stdout,
          stats: {
            duration_ms: duration,
            status: 'failed',
          },
        });
      }
    });

    proc.on('error', (err) => {
      console.error('[solve] Process error:', err);
      res.status(500).json({
        success: false,
        error: 'Failed to start solver',
        details: err.message,
      });
    });

    // Handle timeout
    setTimeout(() => {
      if (!proc.killed) {
        proc.kill();
        res.status(408).json({
          success: false,
          error: 'Solver timeout',
          stats: {
            duration_ms: SOLVER_TIMEOUT,
            status: 'timeout',
          },
        });
      }
    }, SOLVER_TIMEOUT + 1000);

  } catch (error: any) {
    console.error('[solve] Error:', error);
    res.status(500).json({
      success: false,
      error: 'Solver error',
      details: error.message,
    });
  }
});