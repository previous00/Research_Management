const STATUS_LABELS = { todo: '待办', in_progress: '进行中', review: '审核中', done: '已完成' };
const PRIORITY_LABELS = { low: '低', medium: '中', high: '高', urgent: '紧急' };
const ROLE_LABELS = { superadmin: '超级管理员', admin: '项目管理员', member: '普通成员' };

let currentUser = null;
let currentProject = null;
let currentProjectMembers = [];

// --- Init ---
document.addEventListener('DOMContentLoaded', () => {
    if (api.token) {
        api.getMe().then(user => {
            currentUser = user;
            showMain();
        }).catch(() => {
            api.clearToken();
            showAuth();
        });
    } else {
        showAuth();
    }
    setupEventListeners();
});

function setupEventListeners() {
    // Auth tabs
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            const isLogin = tab.dataset.tab === 'login';
            document.getElementById('login-form').style.display = isLogin ? 'block' : 'none';
            document.getElementById('register-form').style.display = isLogin ? 'none' : 'block';
            document.getElementById('auth-error').textContent = '';
        });
    });

    // Login
    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await api.login(
                document.getElementById('login-username').value,
                document.getElementById('login-password').value
            );
            api.setToken(res.token);
            currentUser = res.user;
            showMain();
        } catch (err) {
            document.getElementById('auth-error').textContent = err.message;
        }
    });

    // Register
    document.getElementById('register-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const res = await api.register(
                document.getElementById('reg-username').value,
                document.getElementById('reg-email').value,
                document.getElementById('reg-password').value,
                document.getElementById('reg-display-name').value
            );
            api.setToken(res.token);
            currentUser = res.user;
            showMain();
        } catch (err) {
            document.getElementById('auth-error').textContent = err.message;
        }
    });

    // Nav
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            switchView(btn.dataset.view);
        });
    });

    // Logout
    document.getElementById('logout-btn').addEventListener('click', () => {
        api.clearToken();
        currentUser = null;
        showAuth();
    });

    // Create project
    document.getElementById('create-project-btn').addEventListener('click', showCreateProjectModal);

    // Back to projects
    document.getElementById('back-to-projects').addEventListener('click', () => switchView('projects'));

    // Create task
    document.getElementById('create-task-btn').addEventListener('click', showCreateTaskModal);

    // Members
    document.getElementById('show-members-btn').addEventListener('click', showMembersModal);

    // Progress
    document.getElementById('show-progress-btn').addEventListener('click', showProgressModal);

    // Filters
    document.getElementById('task-status-filter').addEventListener('change', loadProjectTasks);
    document.getElementById('task-priority-filter').addEventListener('change', loadProjectTasks);
    document.getElementById('task-assignee-filter').addEventListener('change', loadProjectTasks);
    document.getElementById('task-keyword-filter').addEventListener('input', debounce(loadProjectTasks, 400));
    document.getElementById('my-task-status-filter').addEventListener('change', loadMyTasks);
    document.getElementById('my-task-priority-filter').addEventListener('change', loadMyTasks);

    // Admin filters
    const adminRoleFilter = document.getElementById('admin-role-filter');
    if (adminRoleFilter) {
        adminRoleFilter.addEventListener('change', loadAdminUsers);
        document.getElementById('admin-user-search').addEventListener('input', debounce(loadAdminUsers, 400));
        document.getElementById('admin-create-user-btn').addEventListener('click', showAdminCreateUserModal);
    }

    // Modal close
    document.querySelector('.modal-close').addEventListener('click', closeModal);
    document.getElementById('modal-overlay').addEventListener('click', (e) => {
        if (e.target === e.currentTarget) closeModal();
    });
}

// --- Page Control ---
function showAuth() {
    document.getElementById('auth-page').classList.add('active');
    document.getElementById('main-page').classList.remove('active');
}

function showMain() {
    document.getElementById('auth-page').classList.remove('active');
    document.getElementById('main-page').classList.add('active');
    document.getElementById('user-display').textContent = currentUser.display_name;

    // 显示角色标识
    const badge = document.getElementById('user-role-badge');
    badge.textContent = ROLE_LABELS[currentUser.role] || '成员';
    badge.className = 'role-badge role-' + currentUser.role;

    // 管理员显示管理面板入口
    const adminBtn = document.querySelector('.nav-admin');
    if (currentUser.role === 'superadmin' || currentUser.role === 'admin') {
        adminBtn.style.display = '';
    } else {
        adminBtn.style.display = 'none';
    }

    loadProjects();
}

function switchView(view) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    if (view === 'projects') {
        document.getElementById('projects-view').classList.add('active');
        loadProjects();
    } else if (view === 'my-tasks') {
        document.getElementById('my-tasks-view').classList.add('active');
        loadMyTasks();
    } else if (view === 'project-detail') {
        document.getElementById('project-detail-view').classList.add('active');
    } else if (view === 'admin') {
        document.getElementById('admin-view').classList.add('active');
        loadAdminPanel();
    }
}

// --- Projects ---
async function loadProjects(page = 1) {
    try {
        const data = await api.getProjects(page);
        const container = document.getElementById('projects-list');
        container.innerHTML = data.items.map(p => `
            <div class="card" onclick="openProject(${p.id})">
                <h4>${escapeHtml(p.name)}</h4>
                <p>${escapeHtml(p.description || '暂无描述')}</p>
                <div class="card-meta">
                    <span>负责人: ${escapeHtml(p.owner_name)}</span>
                    <span>成员: ${p.member_count}</span>
                    <span>任务: ${p.task_count}</span>
                </div>
            </div>
        `).join('');
        renderPagination('projects-pagination', data, loadProjects);
    } catch (err) {
        console.error(err);
    }
}

async function openProject(id) {
    try {
        const project = await api.getProject(id);
        currentProject = project;
        currentProjectMembers = project.members || [];
        document.getElementById('project-title').textContent = project.name;

        // populate assignee filter
        const select = document.getElementById('task-assignee-filter');
        select.innerHTML = '<option value="">全部成员</option>' +
            currentProjectMembers.map(m => `<option value="${m.id}">${escapeHtml(m.display_name)}</option>`).join('');

        switchView('project-detail');
        loadProjectTasks();
    } catch (err) {
        alert(err.message);
    }
}

async function loadProjectTasks(page = 1) {
    if (!currentProject) return;
    if (typeof page !== 'number') page = 1;

    const params = { page };
    const status = document.getElementById('task-status-filter').value;
    const priority = document.getElementById('task-priority-filter').value;
    const assignee = document.getElementById('task-assignee-filter').value;
    const keyword = document.getElementById('task-keyword-filter').value;
    if (status) params.status = status;
    if (priority) params.priority = priority;
    if (assignee) params.assignee_id = assignee;
    if (keyword) params.keyword = keyword;

    try {
        const data = await api.getProjectTasks(currentProject.id, params);
        renderTaskList('project-tasks-list', data.items);
        renderPagination('project-tasks-pagination', data, loadProjectTasks);
    } catch (err) {
        console.error(err);
    }
}

// --- My Tasks ---
async function loadMyTasks(page = 1) {
    if (typeof page !== 'number') page = 1;
    const params = { page };
    const status = document.getElementById('my-task-status-filter').value;
    const priority = document.getElementById('my-task-priority-filter').value;
    if (status) params.status = status;
    if (priority) params.priority = priority;

    try {
        const data = await api.getMyTasks(params);
        renderTaskList('my-tasks-list', data.items);
        renderPagination('my-tasks-pagination', data, loadMyTasks);
    } catch (err) {
        console.error(err);
    }
}

// --- Render ---
function renderTaskList(containerId, tasks) {
    const container = document.getElementById(containerId);
    if (tasks.length === 0) {
        container.innerHTML = '<p style="text-align:center;color:#888;padding:40px;">暂无任务</p>';
        return;
    }
    container.innerHTML = tasks.map(t => `
        <div class="task-item" onclick="showTaskDetail(${t.id})">
            <div class="task-priority priority-${t.priority}"></div>
            <div class="task-info">
                <h4>${escapeHtml(t.title)}</h4>
                <p>${t.due_date ? '截止: ' + formatDate(t.due_date) : ''} ${PRIORITY_LABELS[t.priority]}优先级</p>
            </div>
            <span class="task-status status-${t.status}">${STATUS_LABELS[t.status]}</span>
            <span class="task-assignee">${escapeHtml(t.assignee_name || '未分配')}</span>
        </div>
    `).join('');
}

function renderPagination(containerId, data, loadFn) {
    const container = document.getElementById(containerId);
    if (data.pages <= 1) { container.innerHTML = ''; return; }
    let html = `<button ${data.page <= 1 ? 'disabled' : ''} onclick="(${loadFn.name})(${data.page - 1})">上一页</button>`;
    for (let i = 1; i <= data.pages; i++) {
        if (data.pages > 7 && Math.abs(i - data.page) > 2 && i !== 1 && i !== data.pages) {
            if (i === data.page - 3 || i === data.page + 3) html += '<button disabled>...</button>';
            continue;
        }
        html += `<button class="${i === data.page ? 'active' : ''}" onclick="(${loadFn.name})(${i})">${i}</button>`;
    }
    html += `<button ${data.page >= data.pages ? 'disabled' : ''} onclick="(${loadFn.name})(${data.page + 1})">下一页</button>`;
    container.innerHTML = html;
}

// --- Modals ---
function openModal(title, bodyHtml) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = bodyHtml;
    document.getElementById('modal-overlay').classList.add('active');
}

function closeModal() {
    document.getElementById('modal-overlay').classList.remove('active');
}

function showCreateProjectModal() {
    openModal('创建项目', `
        <form id="create-project-form">
            <div class="form-group">
                <label>项目名称</label>
                <input type="text" id="new-project-name" required>
            </div>
            <div class="form-group">
                <label>项目描述</label>
                <textarea id="new-project-desc"></textarea>
            </div>
            <button type="submit" class="btn btn-primary">创建</button>
        </form>
    `);
    document.getElementById('create-project-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await api.createProject(
                document.getElementById('new-project-name').value,
                document.getElementById('new-project-desc').value
            );
            closeModal();
            loadProjects();
        } catch (err) { alert(err.message); }
    });
}

function showCreateTaskModal() {
    const membersOptions = currentProjectMembers.map(m =>
        `<option value="${m.id}">${escapeHtml(m.display_name)}</option>`
    ).join('');

    openModal('新建任务', `
        <form id="create-task-form">
            <div class="form-group">
                <label>任务标题</label>
                <input type="text" id="new-task-title" required>
            </div>
            <div class="form-group">
                <label>描述</label>
                <textarea id="new-task-desc"></textarea>
            </div>
            <div class="form-group">
                <label>优先级</label>
                <select id="new-task-priority">
                    <option value="low">低</option>
                    <option value="medium" selected>中</option>
                    <option value="high">高</option>
                    <option value="urgent">紧急</option>
                </select>
            </div>
            <div class="form-group">
                <label>指派给</label>
                <select id="new-task-assignee">
                    <option value="">未分配</option>
                    ${membersOptions}
                </select>
            </div>
            <div class="form-group">
                <label>截止日期</label>
                <input type="date" id="new-task-due">
            </div>
            <button type="submit" class="btn btn-primary">创建任务</button>
        </form>
    `);
    document.getElementById('create-task-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            const data = {
                title: document.getElementById('new-task-title').value,
                description: document.getElementById('new-task-desc').value,
                priority: document.getElementById('new-task-priority').value,
                assignee_id: document.getElementById('new-task-assignee').value || null,
                due_date: document.getElementById('new-task-due').value || null
            };
            if (data.assignee_id) data.assignee_id = parseInt(data.assignee_id);
            await api.createTask(currentProject.id, data);
            closeModal();
            loadProjectTasks();
        } catch (err) { alert(err.message); }
    });
}

async function showTaskDetail(taskId) {
    try {
        const task = await api.getTask(taskId);
        const logs = await api.getTaskLogs(taskId);

        // 动态加载任务所属项目的成员列表（解决从"我的任务"进入时成员为空的问题）
        let members = currentProjectMembers;
        if (!currentProject || currentProject.id !== task.project_id) {
            try {
                const proj = await api.getProject(task.project_id);
                members = proj.members || [];
            } catch (e) {
                members = [];
            }
        }

        const isOwnerOrCreator = currentUser.id === task.creator_id ||
            (currentProject && currentProject.owner_id === currentUser.id);

        const membersOptions = members.map(m =>
            `<option value="${m.id}" ${m.id === task.assignee_id ? 'selected' : ''}>${escapeHtml(m.display_name)}</option>`
        ).join('');

        openModal('任务详情', `
            <form id="edit-task-form">
                <div class="form-group">
                    <label>标题</label>
                    <input type="text" id="edit-task-title" value="${escapeHtml(task.title)}" required>
                </div>
                <div class="form-group">
                    <label>描述</label>
                    <textarea id="edit-task-desc">${escapeHtml(task.description || '')}</textarea>
                </div>
                <div class="form-group">
                    <label>状态</label>
                    <select id="edit-task-status">
                        ${Object.entries(STATUS_LABELS).map(([k, v]) =>
                            `<option value="${k}" ${k === task.status ? 'selected' : ''}>${v}</option>`
                        ).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label>优先级</label>
                    <select id="edit-task-priority">
                        ${Object.entries(PRIORITY_LABELS).map(([k, v]) =>
                            `<option value="${k}" ${k === task.priority ? 'selected' : ''}>${v}</option>`
                        ).join('')}
                    </select>
                </div>
                <div class="form-group">
                    <label>指派给</label>
                    <select id="edit-task-assignee">
                        <option value="">未分配</option>
                        ${membersOptions}
                    </select>
                </div>
                <div class="form-group">
                    <label>截止日期</label>
                    <input type="date" id="edit-task-due" value="${task.due_date ? task.due_date.split('T')[0] : ''}">
                </div>
                <button type="submit" class="btn btn-primary">保存修改</button>
                ${isOwnerOrCreator ? '<button type="button" id="delete-task-btn" class="btn btn-danger" style="margin-top:8px">删除任务</button>' : ''}
            </form>
            <hr style="margin:20px 0;border:none;border-top:1px solid #eee;">
            <h4 style="margin-bottom:12px;font-size:14px;">操作记录</h4>
            <div class="log-list">
                ${logs.items.length === 0 ? '<p style="color:#888;font-size:13px;">暂无记录</p>' :
                    logs.items.map(l => `
                        <div class="log-item">
                            <span>${escapeHtml(l.user_name)} - ${escapeHtml(l.action)}</span>
                            ${l.detail ? `<br><span style="color:#666">${escapeHtml(l.detail)}</span>` : ''}
                            <div class="log-meta">${formatDate(l.created_at)}</div>
                        </div>
                    `).join('')}
            </div>
        `);

        document.getElementById('edit-task-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            try {
                const data = {
                    title: document.getElementById('edit-task-title').value,
                    description: document.getElementById('edit-task-desc').value,
                    status: document.getElementById('edit-task-status').value,
                    priority: document.getElementById('edit-task-priority').value,
                    assignee_id: document.getElementById('edit-task-assignee').value || null,
                    due_date: document.getElementById('edit-task-due').value || null
                };
                if (data.assignee_id) data.assignee_id = parseInt(data.assignee_id);
                await api.updateTask(taskId, data);
                closeModal();
                if (currentProject && currentProject.id === task.project_id) {
                    loadProjectTasks();
                }
                if (document.getElementById('my-tasks-view').classList.contains('active')) {
                    loadMyTasks();
                }
            } catch (err) { alert(err.message); }
        });

        const deleteBtn = document.getElementById('delete-task-btn');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', async () => {
                if (!confirm('确认删除该任务？')) return;
                try {
                    await api.deleteTask(taskId);
                    closeModal();
                    loadProjectTasks();
                } catch (err) { alert(err.message); }
            });
        }
    } catch (err) { alert(err.message); }
}

async function showMembersModal() {
    if (!currentProject) return;
    const project = await api.getProject(currentProject.id);
    const isOwner = currentUser.id === project.owner_id;

    let html = '<div class="member-list">';
    html += (project.members || []).map(m => `
        <div class="member-item">
            <div>
                <strong>${escapeHtml(m.display_name)}</strong>
                <span class="role">(${m.role === 'owner' ? '负责人' : '成员'})</span>
            </div>
            ${isOwner && m.id !== project.owner_id ?
                `<button class="btn btn-sm btn-danger" onclick="removeMember(${project.id}, ${m.id})">移除</button>` : ''}
        </div>
    `).join('');
    html += '</div>';

    if (isOwner) {
        html += `
            <div class="add-member-form">
                <input type="text" id="add-member-input" placeholder="输入用户名添加成员">
                <button class="btn btn-primary btn-sm" onclick="addMember()">添加</button>
            </div>
        `;
    }
    openModal('成员管理', html);
}

async function addMember() {
    const username = document.getElementById('add-member-input').value.trim();
    if (!username) return;
    try {
        await api.addMember(currentProject.id, username);
        showMembersModal();
        const project = await api.getProject(currentProject.id);
        currentProject = project;
        currentProjectMembers = project.members || [];
    } catch (err) { alert(err.message); }
}

async function removeMember(projectId, userId) {
    if (!confirm('确认移除该成员？')) return;
    try {
        await api.removeMember(projectId, userId);
        showMembersModal();
        const project = await api.getProject(currentProject.id);
        currentProject = project;
        currentProjectMembers = project.members || [];
    } catch (err) { alert(err.message); }
}

async function showProgressModal() {
    if (!currentProject) return;
    try {
        const data = await api.getProgress(currentProject.id);
        let html = '<div class="stat-grid">';
        html += `<div class="stat-card"><div class="num">${data.total_tasks}</div><div class="label">总任务</div></div>`;
        html += Object.entries(data.status_counts).map(([k, v]) =>
            `<div class="stat-card"><div class="num">${v}</div><div class="label">${STATUS_LABELS[k]}</div></div>`
        ).join('');
        html += '</div>';

        html += '<h4 style="margin-bottom:12px;font-size:14px;">成员进展</h4><div class="progress-grid">';
        html += data.member_progress.map(mp => {
            const pct = mp.total > 0 ? Math.round(mp.done / mp.total * 100) : 0;
            return `
                <div class="progress-card">
                    <div>
                        <strong>${escapeHtml(mp.user.display_name)}</strong>
                        <div style="font-size:12px;color:#888">${mp.done}/${mp.total} 完成</div>
                    </div>
                    <div class="progress-bar-container">
                        <div class="progress-bar" style="width:${pct}%"></div>
                    </div>
                </div>
            `;
        }).join('');
        html += '</div>';
        openModal('任务进展', html);
    } catch (err) { alert(err.message); }
}

// --- Helpers ---
function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatDate(isoStr) {
    if (!isoStr) return '';
    const d = new Date(isoStr);
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
}

function debounce(fn, delay) {
    let timer;
    return function(...args) {
        clearTimeout(timer);
        timer = setTimeout(() => fn.apply(this, args), delay);
    };
}

// --- Admin Panel ---
async function loadAdminPanel() {
    try {
        const stats = await api.adminGetStats();
        const statsHtml = `
            <div class="stat-card"><div class="num">${stats.total_users}</div><div class="label">总用户</div></div>
            <div class="stat-card"><div class="num">${stats.user_by_role.superadmin}</div><div class="label">超级管理员</div></div>
            <div class="stat-card"><div class="num">${stats.user_by_role.admin}</div><div class="label">项目管理员</div></div>
            <div class="stat-card"><div class="num">${stats.user_by_role.member}</div><div class="label">普通成员</div></div>
            <div class="stat-card"><div class="num">${stats.total_projects}</div><div class="label">总项目</div></div>
            <div class="stat-card"><div class="num">${stats.total_tasks}</div><div class="label">总任务</div></div>
        `;
        document.getElementById('admin-stats').innerHTML = statsHtml;
    } catch (err) {
        console.error(err);
    }
    loadAdminUsers();
}

async function loadAdminUsers(page = 1) {
    if (typeof page !== 'number') page = 1;
    const params = { page };
    const role = document.getElementById('admin-role-filter').value;
    const keyword = document.getElementById('admin-user-search').value;
    if (role) params.role = role;
    if (keyword) params.keyword = keyword;

    try {
        const data = await api.adminGetUsers(params);
        const container = document.getElementById('admin-users-list');
        container.innerHTML = '<table class="admin-table"><thead><tr><th>ID</th><th>用户名</th><th>显示名</th><th>邮箱</th><th>角色</th><th>操作</th></tr></thead><tbody>' +
            data.items.map(u => `
                <tr>
                    <td>${u.id}</td>
                    <td>${escapeHtml(u.username)}</td>
                    <td>${escapeHtml(u.display_name)}</td>
                    <td>${escapeHtml(u.email)}</td>
                    <td><span class="role-badge role-${u.role}">${ROLE_LABELS[u.role]}</span></td>
                    <td>
                        ${currentUser.role === 'superadmin' && u.id !== currentUser.id ? `
                            <select onchange="changeUserRole(${u.id}, this.value)" class="role-select">
                                <option value="member" ${u.role==='member'?'selected':''}>普通成员</option>
                                <option value="admin" ${u.role==='admin'?'selected':''}>项目管理员</option>
                                <option value="superadmin" ${u.role==='superadmin'?'selected':''}>超级管理员</option>
                            </select>
                            <button class="btn btn-sm btn-danger" onclick="deleteUser(${u.id})">删除</button>
                        ` : '<span style="color:#888">-</span>'}
                    </td>
                </tr>
            `).join('') + '</tbody></table>';
        renderPagination('admin-users-pagination', data, loadAdminUsers);
    } catch (err) {
        console.error(err);
    }
}

async function changeUserRole(userId, newRole) {
    try {
        await api.adminSetRole(userId, newRole);
        loadAdminUsers();
        loadAdminPanel();
    } catch (err) { alert(err.message); }
}

async function deleteUser(userId) {
    if (!confirm('确认删除该用户？此操作不可恢复！')) return;
    try {
        await api.adminDeleteUser(userId);
        loadAdminUsers();
        loadAdminPanel();
    } catch (err) { alert(err.message); }
}

function showAdminCreateUserModal() {
    openModal('创建用户', `
        <form id="admin-create-user-form">
            <div class="form-group">
                <label>用户名</label>
                <input type="text" id="new-user-username" required>
            </div>
            <div class="form-group">
                <label>邮箱</label>
                <input type="email" id="new-user-email" required>
            </div>
            <div class="form-group">
                <label>显示名称</label>
                <input type="text" id="new-user-display">
            </div>
            <div class="form-group">
                <label>密码</label>
                <input type="password" id="new-user-password" required>
            </div>
            <div class="form-group">
                <label>角色</label>
                <select id="new-user-role">
                    <option value="member">普通成员</option>
                    <option value="admin">项目管理员</option>
                    <option value="superadmin">超级管理员</option>
                </select>
            </div>
            <button type="submit" class="btn btn-primary">创建</button>
        </form>
    `);
    document.getElementById('admin-create-user-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        try {
            await api.adminCreateUser({
                username: document.getElementById('new-user-username').value,
                email: document.getElementById('new-user-email').value,
                display_name: document.getElementById('new-user-display').value,
                password: document.getElementById('new-user-password').value,
                role: document.getElementById('new-user-role').value
            });
            closeModal();
            loadAdminUsers();
            loadAdminPanel();
        } catch (err) { alert(err.message); }
    });
}
