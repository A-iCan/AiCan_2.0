import { test, expect } from '@playwright/test';

test.describe('Task Management', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display the TaskFlow homepage', async ({ page }) => {
    await expect(page).toHaveTitle(/TaskFlow/);
    await expect(page.locator('h1')).toContainText('TaskFlow');
    await expect(page.locator('text=Manage your tasks efficiently')).toBeVisible();
  });

  test('should create a new task', async ({ page }) => {
    // Click on New Task button
    await page.click('button:has-text("New Task")');
    
    // Fill in the form
    await page.fill('input[id="title"]', 'E2E Test Task');
    await page.fill('textarea[id="description"]', 'This is a test task created by E2E tests');
    await page.selectOption('select[id="priority"]', 'HIGH');
    
    // Set due date to tomorrow
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    const dateString = tomorrow.toISOString().split('T')[0];
    await page.fill('input[id="dueDate"]', dateString);
    
    // Submit the form
    await page.click('button:has-text("Create Task")');
    
    // Verify the task appears in the list
    await expect(page.locator('text=E2E Test Task')).toBeVisible();
    await expect(page.locator('text=This is a test task created by E2E tests')).toBeVisible();
    await expect(page.locator('text=high')).toBeVisible();
  });

  test('should filter tasks by status', async ({ page }) => {
    // Create multiple tasks first
    await createTask(page, 'Todo Task', 'TODO');
    await createTask(page, 'In Progress Task', 'IN_PROGRESS');
    await createTask(page, 'Done Task', 'DONE');
    
    // Filter by TODO status
    await page.selectOption('select[id="status"]', 'TODO');
    await expect(page.locator('text=Todo Task')).toBeVisible();
    await expect(page.locator('text=In Progress Task')).not.toBeVisible();
    await expect(page.locator('text=Done Task')).not.toBeVisible();
    
    // Clear filter
    await page.selectOption('select[id="status"]', '');
    await expect(page.locator('text=Todo Task')).toBeVisible();
    await expect(page.locator('text=In Progress Task')).toBeVisible();
    await expect(page.locator('text=Done Task')).toBeVisible();
  });

  test('should update task status', async ({ page }) => {
    // Create a task
    await createTask(page, 'Status Update Task', 'TODO');
    
    // Click on the task card
    await page.click('text=Status Update Task');
    
    // Click on IN PROGRESS status button
    await page.click('button:has-text("IN PROGRESS")');
    
    // Verify status changed
    await expect(page.locator('.bg-blue-100').filter({ hasText: 'IN PROGRESS' })).toBeVisible();
  });

  test('should search for tasks', async ({ page }) => {
    // Create tasks
    await createTask(page, 'Searchable Task', 'TODO');
    await createTask(page, 'Another Task', 'TODO');
    
    // Search for specific task
    await page.fill('input[id="search"]', 'Searchable');
    
    // Verify search results
    await expect(page.locator('text=Searchable Task')).toBeVisible();
    await expect(page.locator('text=Another Task')).not.toBeVisible();
    
    // Clear search
    await page.fill('input[id="search"]', '');
    await expect(page.locator('text=Another Task')).toBeVisible();
  });

  test('should sort tasks by priority', async ({ page }) => {
    // Create tasks with different priorities
    await createTask(page, 'Low Priority', 'TODO', 'LOW');
    await createTask(page, 'High Priority', 'TODO', 'HIGH');
    await createTask(page, 'Urgent Priority', 'TODO', 'URGENT');
    
    // Sort by priority
    await page.selectOption('select[id="sort"]', 'priority');
    
    // Verify order (assuming descending by default)
    const taskTitles = await page.locator('h3').allTextContents();
    expect(taskTitles.indexOf('Urgent Priority')).toBeLessThan(taskTitles.indexOf('Low Priority'));
  });

  test('should delete a task', async ({ page }) => {
    // Create a task
    await createTask(page, 'Task to Delete', 'TODO');
    
    // Mock confirm dialog
    page.on('dialog', dialog => dialog.accept());
    
    // Click delete button
    await page.click('text=Task to Delete >> .. >> button:has-text("×")');
    
    // Verify task is removed
    await expect(page.locator('text=Task to Delete')).not.toBeVisible();
  });

  test('should show overdue tasks with special styling', async ({ page }) => {
    // Create an overdue task
    await page.click('button:has-text("New Task")');
    await page.fill('input[id="title"]', 'Overdue Task');
    
    // Set due date to yesterday
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const dateString = yesterday.toISOString().split('T')[0];
    await page.fill('input[id="dueDate"]', dateString);
    
    await page.click('button:has-text("Create Task")');
    
    // Verify overdue styling
    const taskCard = page.locator('text=Overdue Task').locator('..');
    await expect(taskCard).toHaveClass(/ring-2 ring-red-300/);
  });
});

// Helper function to create a task
async function createTask(
  page: any,
  title: string,
  status: string,
  priority: string = 'MEDIUM'
) {
  await page.click('button:has-text("New Task")');
  await page.fill('input[id="title"]', title);
  await page.selectOption('select[id="priority"]', priority);
  await page.click('button:has-text("Create Task")');
  
  if (status !== 'TODO') {
    await page.click(`text=${title}`);
    await page.click(`button:has-text("${status.replace('_', ' ')}")`);
  }
}