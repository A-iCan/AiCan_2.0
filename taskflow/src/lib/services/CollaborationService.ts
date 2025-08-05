import { Server as SocketIOServer } from 'socket.io';
import { 
  UserPresence, 
  RealtimeUpdate, 
  TaskComment, 
  EditHistory 
} from '@/types/collaboration';
import { Task } from '@/types/task';

export interface RoomManager {
  createRoom(taskId: string): TaskRoom;
  getTaskRoom(taskId: string): TaskRoom | null;
  removeRoom(taskId: string): void;
}

export interface TaskRoom {
  id: string;
  users: Map<string, UserPresence>;
  broadcast(data: RealtimeUpdate): void;
  addUser(userId: string, presence: UserPresence): void;
  removeUser(userId: string): void;
}

export interface ConflictResolver {
  resolve(edits: Edit[]): ResolvedEdit;
}

export interface Edit {
  userId: string;
  fieldName: string;
  oldValue: any;
  newValue: any;
  timestamp: Date;
  version: number;
}

export interface ResolvedEdit {
  fieldName: string;
  finalValue: any;
  conflicts: ConflictInfo[];
}

export interface ConflictInfo {
  userId: string;
  rejectedValue: any;
  reason: string;
}

export class CollaborationService {
  private io: SocketIOServer;
  private roomManager: RoomManager;
  private conflictResolver: ConflictResolver;
  private presenceMap: Map<string, UserPresence>;

  constructor(
    io: SocketIOServer,
    roomManager: RoomManager,
    conflictResolver: ConflictResolver
  ) {
    this.io = io;
    this.roomManager = roomManager;
    this.conflictResolver = conflictResolver;
    this.presenceMap = new Map();
    
    this.setupSocketHandlers();
  }

  private setupSocketHandlers() {
    this.io.on('connection', (socket) => {
      socket.on('join_task', async (data) => {
        const { taskId, userId } = data;
        socket.join(`task:${taskId}`);
        
        const presence: UserPresence = {
          userId,
          taskId,
          action: 'viewing',
          timestamp: new Date(),
          sessionId: socket.id
        };
        
        this.presenceMap.set(socket.id, presence);
        this.broadcastPresenceUpdate(taskId);
      });

      socket.on('leave_task', async (data) => {
        const { taskId } = data;
        socket.leave(`task:${taskId}`);
        
        this.presenceMap.delete(socket.id);
        this.broadcastPresenceUpdate(taskId);
      });

      socket.on('start_editing', async (data) => {
        const { taskId, fieldName } = data;
        const presence = this.presenceMap.get(socket.id);
        
        if (presence) {
          presence.action = 'editing';
          this.broadcastPresenceUpdate(taskId);
          
          // Lock the field for editing
          this.lockField(taskId, fieldName, presence.userId);
        }
      });

      socket.on('stop_editing', async (data) => {
        const { taskId, fieldName } = data;
        const presence = this.presenceMap.get(socket.id);
        
        if (presence) {
          presence.action = 'viewing';
          this.broadcastPresenceUpdate(taskId);
          
          // Unlock the field
          this.unlockField(taskId, fieldName);
        }
      });

      socket.on('task_update', async (data) => {
        const { taskId, update } = data;
        const presence = this.presenceMap.get(socket.id);
        
        if (presence) {
          this.broadcastTaskUpdate(taskId, {
            type: 'task_updated',
            taskId,
            userId: presence.userId,
            data: update,
            timestamp: new Date()
          });
        }
      });

      socket.on('add_comment', async (data) => {
        const { taskId, comment } = data;
        const presence = this.presenceMap.get(socket.id);
        
        if (presence) {
          this.broadcastTaskUpdate(taskId, {
            type: 'comment_added',
            taskId,
            userId: presence.userId,
            data: comment,
            timestamp: new Date()
          });
        }
      });

      socket.on('disconnect', () => {
        const presence = this.presenceMap.get(socket.id);
        if (presence) {
          this.presenceMap.delete(socket.id);
          this.broadcastPresenceUpdate(presence.taskId);
        }
      });
    });
  }

  broadcastTaskUpdate(taskId: string, update: RealtimeUpdate) {
    this.io.to(`task:${taskId}`).emit('realtime_update', update);
    
    // Store update in history
    this.storeEditHistory({
      id: this.generateId(),
      taskId,
      userId: update.userId,
      fieldName: update.data.fieldName || 'unknown',
      oldValue: update.data.oldValue,
      newValue: update.data.newValue,
      timestamp: update.timestamp
    });
  }

  private broadcastPresenceUpdate(taskId: string) {
    const taskPresences = Array.from(this.presenceMap.values())
      .filter(p => p.taskId === taskId);
    
    this.io.to(`task:${taskId}`).emit('presence_update', {
      taskId,
      users: taskPresences
    });
  }

  async handleConcurrentEdits(taskId: string, edits: Edit[]): Promise<ResolvedEdit> {
    // Sort edits by timestamp
    edits.sort((a, b) => a.timestamp.getTime() - b.timestamp.getTime());
    
    // Group edits by field
    const editsByField = new Map<string, Edit[]>();
    edits.forEach(edit => {
      const fieldEdits = editsByField.get(edit.fieldName) || [];
      fieldEdits.push(edit);
      editsByField.set(edit.fieldName, fieldEdits);
    });
    
    // Resolve conflicts for each field
    const resolvedEdits: ResolvedEdit[] = [];
    for (const [fieldName, fieldEdits] of Array.from(editsByField.entries())) {
      const resolved = this.conflictResolver.resolve(fieldEdits);
      resolvedEdits.push(resolved);
    }
    
    // For simplicity, return the first resolved edit
    return resolvedEdits[0];
  }

  private lockField(taskId: string, fieldName: string, userId: string) {
    const lockKey = `${taskId}:${fieldName}`;
    // Implementation would use Redis or similar for distributed locking
    this.io.to(`task:${taskId}`).emit('field_locked', {
      taskId,
      fieldName,
      lockedBy: userId
    });
  }

  private unlockField(taskId: string, fieldName: string) {
    const lockKey = `${taskId}:${fieldName}`;
    // Remove lock from Redis
    this.io.to(`task:${taskId}`).emit('field_unlocked', {
      taskId,
      fieldName
    });
  }

  async addComment(taskId: string, comment: Omit<TaskComment, 'id' | 'createdAt' | 'updatedAt'>): Promise<TaskComment> {
    const newComment: TaskComment = {
      id: this.generateId(),
      ...comment,
      createdAt: new Date(),
      updatedAt: new Date()
    };
    
    // Save to database
    await this.saveComment(newComment);
    
    // Broadcast to all users
    this.broadcastTaskUpdate(taskId, {
      type: 'comment_added',
      taskId,
      userId: comment.userId,
      data: newComment,
      timestamp: new Date()
    });
    
    // Send notifications for mentions
    if (comment.mentions && comment.mentions.length > 0) {
      await this.notifyMentionedUsers(comment.mentions, taskId, comment.userId);
    }
    
    return newComment;
  }

  async getActiveUsers(taskId: string): Promise<UserPresence[]> {
    return Array.from(this.presenceMap.values())
      .filter(p => p.taskId === taskId);
  }

  private async saveComment(comment: TaskComment): Promise<void> {
    // Database save implementation
  }

  private async storeEditHistory(history: EditHistory): Promise<void> {
    // Database save implementation
  }

  private async notifyMentionedUsers(mentions: any[], taskId: string, authorId: string): Promise<void> {
    // Send notifications implementation
  }

  private generateId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }
}

export class SimpleConflictResolver implements ConflictResolver {
  resolve(edits: Edit[]): ResolvedEdit {
    if (edits.length === 0) {
      throw new Error('No edits to resolve');
    }
    
    // Last-write-wins strategy
    const lastEdit = edits[edits.length - 1];
    const conflicts: ConflictInfo[] = [];
    
    // Mark all other edits as conflicts
    edits.slice(0, -1).forEach(edit => {
      conflicts.push({
        userId: edit.userId,
        rejectedValue: edit.newValue,
        reason: 'Overwritten by later edit'
      });
    });
    
    return {
      fieldName: lastEdit.fieldName,
      finalValue: lastEdit.newValue,
      conflicts
    };
  }
}

export class OperationalTransformResolver implements ConflictResolver {
  resolve(edits: Edit[]): ResolvedEdit {
    // Implement operational transformation for text fields
    // This is a simplified version
    if (edits.length === 0) {
      throw new Error('No edits to resolve');
    }
    
    const fieldName = edits[0].fieldName;
    let finalValue = edits[0].oldValue;
    const conflicts: ConflictInfo[] = [];
    
    // Apply transformations in order
    for (const edit of edits) {
      if (typeof edit.newValue === 'string' && typeof finalValue === 'string') {
        // Simple text merge - in reality, this would use OT algorithms
        finalValue = this.mergeTexts(finalValue, edit.oldValue, edit.newValue);
      } else {
        // Non-text fields use last-write-wins
        finalValue = edit.newValue;
      }
    }
    
    return {
      fieldName,
      finalValue,
      conflicts
    };
  }
  
  private mergeTexts(current: string, oldValue: string, newValue: string): string {
    // Simplified text merge - real implementation would use diff algorithms
    if (current === oldValue) {
      return newValue;
    }
    // If texts have diverged, append the new content
    return current + '\n[Merged]: ' + newValue;
  }
}