import { jest, describe, it, expect, afterEach } from '@jest/globals';
import { readFromSource } from '../src/cli';
import fs from 'fs';
import clipboardy from 'clipboardy';
import { SessionLogger } from '../src/notionHub';

describe('readFromSource', () => {
  afterEach(() => {
    jest.restoreAllMocks();
  });

  it('should read from a file if --file is provided', async () => {
    jest.spyOn(fs, 'existsSync').mockReturnValue(true);
    jest.spyOn(fs, 'readFileSync').mockReturnValue('file content');

    const { content, sourceDescription } = await readFromSource({ file: 'test.txt' });

    expect(content).toBe('file content');
    expect(sourceDescription).toBe('file: test.txt');
  });

  it('should read from the clipboard if --clipboard is provided', async () => {
    jest.spyOn(clipboardy, 'read').mockResolvedValue('clipboard content');

    const { content, sourceDescription } = await readFromSource({ clipboard: true });

    expect(content).toBe('clipboard content');
    expect(sourceDescription).toBe('clipboard');
  });

  it('should read from the last session if no source is provided', async () => {
    jest.spyOn(SessionLogger.prototype, 'lastSessionDir').mockReturnValue('/logs/last-session');
    jest.spyOn(fs, 'existsSync').mockReturnValue(true);
    jest.spyOn(fs, 'readFileSync').mockReturnValue('last session content');

    const { content, sourceDescription } = await readFromSource({});

    expect(content).toBe('last session content');
    expect(sourceDescription).toBe('last session: /logs/last-session');
  });
});
