const API_BASE = '/api';

class Api {
    constructor() {
        this.token = localStorage.getItem('token');
    }

    setToken(token) {
        this.token = token;
        localStorage.setItem('token', token);
    }

    clearToken() {
        this.token = null;
        localStorage.removeItem('token');
    }

    async request(path, options = {}) {
        const headers = { 'Content-Type': 'application/json' };
        if (this.token) headers['Authorization'] = `Bearer ${this.token}`;

        const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || '请求失败');
        return data;
    }

    // Auth
    login(username, password) {
        return this.request('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
    }

    register(username, email, password, display_name) {
        return this.request('/auth/register', {
            method: 'POST',
            body: JSON.stringify({ username, email, password, display_name })
        });
    }

    getMe() { return this.request('/auth/me'); }

    // Projects
    getProjects(page = 1) {
        return this.request(`/projects?page=${page}`);
    }

    createProject(name, description) {
        return this.request('/projects', {
            method: 'POST',
            body: JSON.stringify({ name, description })
        });
    }

    getProject(id) { return this.request(`/projects/${id}`); }

    updateProject(id, data) {
        return this.request(`/projects/${id}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    addMember(projectId, username, role = 'member') {
        return this.request(`/projects/${projectId}/members`, {
            method: 'POST',
            body: JSON.stringify({ username, role })
        });
    }

    removeMember(projectId, userId) {
        return this.request(`/projects/${projectId}/members/${userId}`, { method: 'DELETE' });
    }

    getProgress(projectId) {
        return this.request(`/projects/${projectId}/progress`);
    }

    // Tasks
    getProjectTasks(projectId, params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/projects/${projectId}/tasks?${query}`);
    }

    getMyTasks(params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/tasks/my?${query}`);
    }

    createTask(projectId, data) {
        return this.request(`/projects/${projectId}/tasks`, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    getTask(id) { return this.request(`/tasks/${id}`); }

    updateTask(id, data) {
        return this.request(`/tasks/${id}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    deleteTask(id) {
        return this.request(`/tasks/${id}`, { method: 'DELETE' });
    }

    getTaskLogs(taskId, page = 1) {
        return this.request(`/tasks/${taskId}/logs?page=${page}`);
    }

    // Users
    searchUsers(q) {
        return this.request(`/users/search?q=${encodeURIComponent(q)}`);
    }

    // Admin
    adminGetUsers(params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/admin/users?${query}`);
    }

    adminCreateUser(data) {
        return this.request('/admin/users', {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    adminSetRole(userId, role) {
        return this.request(`/admin/users/${userId}/role`, {
            method: 'PUT',
            body: JSON.stringify({ role })
        });
    }

    adminDeleteUser(userId) {
        return this.request(`/admin/users/${userId}`, { method: 'DELETE' });
    }

    adminGetStats() {
        return this.request('/admin/stats');
    }
}

const api = new Api();
