export interface TaskComment {
  id: string;
  taskId: string;
  userId: string;
  content: string;
  createdAt: Date;
  updatedAt: Date;
  mentions: Mention[];
  attachments?: Attachment[];
}

export interface Mention {
  userId: string;
  position: number;
  length: number;
}

export interface Attachment {
  id: string;
  fileName: string;
  fileSize: number;
  fileType: string;
  url: string;
}

export interface UserPresence {
  userId: string;
  taskId: string;
  action: 'viewing' | 'editing' | 'commenting';
  timestamp: Date;
  cursorPosition?: number;
  sessionId: string;
}

export interface EditHistory {
  id: string;
  taskId: string;
  userId: string;
  fieldName: string;
  oldValue: any;
  newValue: any;
  timestamp: Date;
}

export interface CollaborativeTask {
  comments: TaskComment[];
  mentions: Mention[];
  watchers: string[];
  editHistory: EditHistory[];
  livePresence: UserPresence[];
}

export interface RealtimeUpdate {
  type: 'task_updated' | 'comment_added' | 'user_joined' | 'user_left' | 'task_deleted';
  taskId: string;
  userId: string;
  data: any;
  timestamp: Date;
}