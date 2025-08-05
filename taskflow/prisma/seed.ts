import { PrismaClient, TaskStatus, TaskPriority } from '@prisma/client';

const prisma = new PrismaClient();

async function main() {
  console.log('🌱 Starting database seed...');

  // Create default user
  const user = await prisma.user.upsert({
    where: { email: 'demo@taskflow.app' },
    update: {},
    create: {
      email: 'demo@taskflow.app',
      name: 'Demo User',
    },
  });

  console.log('✅ Created user:', user.email);

  // Create default tags
  const tags = await Promise.all([
    prisma.tag.upsert({
      where: { name: 'bug' },
      update: {},
      create: { name: 'bug', color: '#EF4444' },
    }),
    prisma.tag.upsert({
      where: { name: 'feature' },
      update: {},
      create: { name: 'feature', color: '#10B981' },
    }),
    prisma.tag.upsert({
      where: { name: 'documentation' },
      update: {},
      create: { name: 'documentation', color: '#3B82F6' },
    }),
    prisma.tag.upsert({
      where: { name: 'enhancement' },
      update: {},
      create: { name: 'enhancement', color: '#8B5CF6' },
    }),
  ]);

  console.log(`✅ Created ${tags.length} tags`);

  // Create default project
  const project = await prisma.project.upsert({
    where: { id: 'default-project' },
    update: {},
    create: {
      id: 'default-project',
      name: 'Default Project',
      description: 'A default project for organizing tasks',
      userId: user.id,
    },
  });

  console.log('✅ Created project:', project.name);

  // Create sample tasks
  const tasks = await Promise.all([
    prisma.task.create({
      data: {
        title: 'Complete TaskFlow documentation',
        description: 'Write comprehensive documentation for the TaskFlow application including API reference and user guide',
        status: TaskStatus.IN_PROGRESS,
        priority: TaskPriority.HIGH,
        userId: user.id,
        projectId: project.id,
        dueDate: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000), // 7 days from now
        tags: {
          connect: [{ name: 'documentation' }],
        },
      },
    }),
    prisma.task.create({
      data: {
        title: 'Fix authentication bug',
        description: 'Users are unable to log in with social providers',
        status: TaskStatus.TODO,
        priority: TaskPriority.URGENT,
        userId: user.id,
        projectId: project.id,
        dueDate: new Date(Date.now() + 2 * 24 * 60 * 60 * 1000), // 2 days from now
        tags: {
          connect: [{ name: 'bug' }],
        },
      },
    }),
    prisma.task.create({
      data: {
        title: 'Implement dark mode',
        description: 'Add dark mode support throughout the application',
        status: TaskStatus.TODO,
        priority: TaskPriority.MEDIUM,
        userId: user.id,
        projectId: project.id,
        tags: {
          connect: [{ name: 'feature' }, { name: 'enhancement' }],
        },
      },
    }),
    prisma.task.create({
      data: {
        title: 'Optimize database queries',
        description: 'Review and optimize slow database queries identified in performance monitoring',
        status: TaskStatus.REVIEW,
        priority: TaskPriority.HIGH,
        userId: user.id,
        projectId: project.id,
        tags: {
          connect: [{ name: 'enhancement' }],
        },
      },
    }),
    prisma.task.create({
      data: {
        title: 'Set up automated backups',
        description: 'Configure automated daily backups for the production database',
        status: TaskStatus.DONE,
        priority: TaskPriority.HIGH,
        userId: user.id,
        projectId: project.id,
      },
    }),
  ]);

  console.log(`✅ Created ${tasks.length} sample tasks`);
  console.log('🎉 Database seed completed successfully!');
}

main()
  .then(async () => {
    await prisma.$disconnect();
  })
  .catch(async (e) => {
    console.error('❌ Error seeding database:', e);
    await prisma.$disconnect();
    process.exit(1);
  });