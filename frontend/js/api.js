const API_BASE = 'http://127.0.0.1:5000/api';

const api = {
    getToken() {
        return localStorage.getItem('token');
    },

    getHeaders() {
        const headers = { 'Content-Type': 'application/json' };
        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        return headers;
    },

    async request(method, path, data = null) {
        const options = {
            method,
            headers: this.getHeaders(),
        };
        if (data) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(`${API_BASE}${path}`, options);
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || '请求失败');
        }
        return result;
    },

    // 认证
    login(username, password) {
        return this.request('POST', '/auth/login', { username, password });
    },

    register(username, password) {
        return this.request('POST', '/auth/register', { username, password });
    },

    // 设备
    getEquipmentList(search = '', type = '') {
        let params = new URLSearchParams();
        if (search) params.append('search', search);
        if (type) params.append('type', type);
        const query = params.toString();
        return this.request('GET', `/equipment${query ? '?' + query : ''}`);
    },

    getEquipmentTypes() {
        return this.request('GET', '/equipment/types');
    },

    getEquipmentDetail(id) {
        return this.request('GET', `/equipment/${id}`);
    },

    createEquipment(data) {
        return this.request('POST', '/equipment', data);
    },

    updateEquipment(id, data) {
        return this.request('PUT', `/equipment/${id}`, data);
    },

    deleteEquipment(id) {
        return this.request('DELETE', `/equipment/${id}`);
    },

    updateEquipmentStatus(id, status) {
        return this.request('PUT', `/equipment/${id}/status`, { status });
    },

    // 预约
    createReservation(data) {
        return this.request('POST', '/reservations', data);
    },

    getReservations(status = '') {
        let params = new URLSearchParams();
        if (status) params.append('status', status);
        const query = params.toString();
        return this.request('GET', `/reservations${query ? '?' + query : ''}`);
    },

    updateReservationStatus(id, status, reject_reason = '') {
        return this.request('PUT', `/reservations/${id}/status`, { status, reject_reason });
    },

    // 使用记录
    createUsageRecord(data) {
        return this.request('POST', '/usage-records', data);
    },

    getUsageRecords(equipmentId = '', isAbnormal = '') {
        let params = new URLSearchParams();
        if (equipmentId) params.append('equipment_id', equipmentId);
        if (isAbnormal) params.append('is_abnormal', isAbnormal);
        const query = params.toString();
        return this.request('GET', `/usage-records${query ? '?' + query : ''}`);
    },

    markAbnormal(id, isAbnormal, abnormalNote = '') {
        return this.request('PUT', `/usage-records/${id}/abnormal`, {
            is_abnormal: isAbnormal,
            abnormal_note: abnormalNote
        });
    },

    releaseEquipment(recordId) {
        return this.request('PUT', `/usage-records/${recordId}/release`);
    }
};
