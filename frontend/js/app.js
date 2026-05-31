const { createApp } = Vue;

createApp({
    data() {
        return {
            isLoggedIn: false,
            user: {},
            authMode: 'login',
            authForm: { username: '', password: '', confirmPassword: '' },
            currentView: 'equipment',

            // 设备相关
            equipmentList: [],
            equipmentTypes: [],
            searchKeyword: '',
            searchType: '',
            currentEquipment: null,
            showDetailModal: false,

            // 预约相关
            reservationList: [],
            reservationForm: { start_time: '', end_time: '', purpose: '', duration: '' },
            reservationStatusFilter: '',
            showRejectModal: false,
            rejectingReservationId: null,
            rejectReason: '',

            // 管理相关
            showAddModal: false,
            editingEquipment: null,
            equipmentForm: { name: '', type: '', model: '', location: '', description: '' },

            // 提示
            toast: { show: false, message: '', type: 'success' }
        };
    },

    mounted() {
        const token = localStorage.getItem('token');
        const user = localStorage.getItem('user');
        if (token && user) {
            this.isLoggedIn = true;
            this.user = JSON.parse(user);
            this.loadEquipment();
            this.loadReservations();
        }
    },

    methods: {
        showToast(message, type = 'success') {
            this.toast = { show: true, message, type };
            setTimeout(() => { this.toast.show = false; }, 3000);
        },

        statusText(status) {
            const map = { available: '可用', in_use: '使用中', maintenance: '维护中' };
            return map[status] || status;
        },

        reservationStatusText(status) {
            const map = { pending: '待审批', approved: '已通过', rejected: '已驳回', cancelled: '已取消' };
            return map[status] || status;
        },

        formatTime(isoStr) {
            if (!isoStr) return '';
            return isoStr.replace('T', ' ').substring(0, 16);
        },

        // 认证
        async handleLogin() {
            try {
                const result = await api.login(this.authForm.username, this.authForm.password);
                localStorage.setItem('token', result.token);
                localStorage.setItem('user', JSON.stringify(result.user));
                this.isLoggedIn = true;
                this.user = result.user;
                this.showToast('登录成功');
                this.loadEquipment();
                this.loadReservations();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        async handleRegister() {
            if (this.authForm.password !== this.authForm.confirmPassword) {
                this.showToast('两次密码输入不一致', 'error');
                return;
            }
            try {
                await api.register(this.authForm.username, this.authForm.password);
                this.showToast('注册成功，请登录');
                this.authMode = 'login';
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        logout() {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            this.isLoggedIn = false;
            this.user = {};
            this.currentView = 'equipment';
        },

        // 设备
        async loadEquipment() {
            try {
                this.equipmentList = await api.getEquipmentList(this.searchKeyword, this.searchType);
                const types = await api.getEquipmentTypes();
                this.equipmentTypes = types;
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        searchEquipment() {
            this.loadEquipment();
        },

        async viewEquipmentDetail(id) {
            try {
                this.currentEquipment = await api.getEquipmentDetail(id);
                this.reservationForm = { start_time: '', end_time: '', purpose: '', duration: '' };
                this.showDetailModal = true;
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        // 预约
        async submitReservation() {
            const startTime = this.reservationForm.start_time;
            const endTime = this.reservationForm.end_time;

            if (!startTime || !endTime) {
                this.showToast('请选择开始时间和结束时间', 'error');
                return;
            }

            if (!this.reservationForm.purpose.trim()) {
                this.showToast('请填写使用目的', 'error');
                return;
            }

            if (!this.reservationForm.duration || this.reservationForm.duration <= 0) {
                this.showToast('请填写预计时长', 'error');
                return;
            }

            const now = new Date();
            const startDate = new Date(startTime);
            const endDate = new Date(endTime);

            if (startDate < now) {
                this.showToast('开始时间不能早于当前时间', 'error');
                return;
            }

            if (endDate <= startDate) {
                this.showToast('结束时间必须晚于开始时间', 'error');
                return;
            }

            const formatForApi = (val) => {
                if (val.length === 16) return val + ':00';
                return val;
            };

            try {
                await api.createReservation({
                    equipment_id: this.currentEquipment.id,
                    start_time: formatForApi(startTime),
                    end_time: formatForApi(endTime),
                    purpose: this.reservationForm.purpose.trim(),
                    duration: parseFloat(this.reservationForm.duration)
                });
                this.showToast('预约提交成功');
                this.showDetailModal = false;
                this.loadReservations();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        async loadReservations() {
            try {
                this.reservationList = await api.getReservations(this.reservationStatusFilter);
            } catch (e) {
                // ignore if not logged in
            }
        },

        async approveReservation(id) {
            try {
                await api.updateReservationStatus(id, 'approved');
                this.showToast('审批通过');
                this.loadReservations();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        showRejectDialog(id) {
            this.rejectingReservationId = id;
            this.rejectReason = '';
            this.showRejectModal = true;
        },

        async confirmReject() {
            if (!this.rejectReason.trim()) {
                this.showToast('请填写驳回原因', 'error');
                return;
            }
            try {
                await api.updateReservationStatus(this.rejectingReservationId, 'rejected', this.rejectReason.trim());
                this.showToast('已驳回');
                this.showRejectModal = false;
                this.rejectingReservationId = null;
                this.rejectReason = '';
                this.loadReservations();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        // 管理
        editEquipment(eq) {
            this.editingEquipment = eq;
            this.equipmentForm = {
                name: eq.name,
                type: eq.type,
                model: eq.model || '',
                location: eq.location || '',
                description: eq.description || ''
            };
            this.showAddModal = true;
        },

        closeEquipmentModal() {
            this.showAddModal = false;
            this.editingEquipment = null;
            this.equipmentForm = { name: '', type: '', model: '', location: '', description: '' };
        },

        async saveEquipment() {
            try {
                if (this.editingEquipment) {
                    await api.updateEquipment(this.editingEquipment.id, this.equipmentForm);
                    this.showToast('设备更新成功');
                } else {
                    await api.createEquipment(this.equipmentForm);
                    this.showToast('设备添加成功');
                }
                this.closeEquipmentModal();
                this.loadEquipment();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        async deleteEquipment(id) {
            if (!confirm('确定要删除该设备吗？')) return;
            try {
                await api.deleteEquipment(id);
                this.showToast('设备已删除');
                this.loadEquipment();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        },

        async changeEquipmentStatus(id, status) {
            try {
                await api.updateEquipmentStatus(id, status);
                this.showToast('状态已更新');
                this.loadEquipment();
            } catch (e) {
                this.showToast(e.message, 'error');
            }
        }
    }
}).mount('#app');
