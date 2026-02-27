const app = getApp()

Page({
    data: {
        baseUrl: '',
        currentCategory: 'all',
        clothesList: []
    },

    onLoad() {
        this.setData({
            baseUrl: app.globalData.baseUrl
        })

        // 监听userId准备完毕（解决异步登录问题）
        if (app.globalData.userId) {
            this.fetchClothes()
        } else {
            app.userInfoReadyCallback = res => {
                this.fetchClothes()
            }
        }
    },

    onShow() {
        // 每次显示页面刷新数据 (可能有新入库)
        if (app.globalData.userId) {
            this.fetchClothes()
        }
    },

    fetchClothes() {
        wx.showLoading({ title: '加载中' })
        let query = ''
        if (this.data.currentCategory !== 'all') {
            query = `?category=${this.data.currentCategory}`
        }

        app.request(`/clothes/user/${app.globalData.userId}${query}`).then(res => {
            this.setData({ clothesList: res })
            wx.hideLoading()
        }).catch(() => {
            wx.hideLoading()
            this.setData({ clothesList: [] })
        })
    },

    switchCategory(e) {
        const id = e.currentTarget.dataset.id
        this.setData({ currentCategory: id })
        this.fetchClothes()
    },

    deleteClothes(e) {
        const id = e.currentTarget.dataset.id;
        wx.showModal({
            title: '确认删除',
            content: '是否将这件衣服从衣柜中移除？',
            success: (res) => {
                if (res.confirm) {
                    wx.showLoading({ title: '删除中' })
                    app.request(`/clothes/${id}?user_id=${app.globalData.userId}`, 'DELETE').then(() => {
                        wx.hideLoading()
                        wx.showToast({ title: '已删除' })
                        this.fetchClothes()
                    }).catch(() => {
                        wx.hideLoading()
                    })
                }
            }
        })
    },

    chooseClothes(e) {
        const item = e.currentTarget.dataset.item;
        // 把选中的衣服存在全局变量里
        app.globalData.selectedClothes = item;

        wx.showToast({
            title: '已选择该衣服',
            icon: 'success',
            duration: 800
        });

        // 延迟跳转回试衣间页
        setTimeout(() => {
            wx.switchTab({
                url: '/pages/tryon/tryon'
            });
        }, 800);
    }
})
