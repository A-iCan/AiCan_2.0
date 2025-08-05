export interface TaskFilters {
  status?: string;
  priority?: string;
  projectId?: string;
  searchQuery: string;
  dueBefore?: Date;
  dueAfter?: Date;
  tagIds?: string[];
}

export interface ITaskFiltersStore {
  filters: TaskFilters;
  setStatusFilter: (status?: string) => void;
  setPriorityFilter: (priority?: string) => void;
  setProjectFilter: (projectId?: string) => void;
  setSearchQuery: (query: string) => void;
  setDateRangeFilter: (dueBefore?: Date, dueAfter?: Date) => void;
  setTagsFilter: (tagIds: string[]) => void;
  clearFilters: () => void;
  getActiveFilterCount: () => number;
}