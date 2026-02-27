const app = getApp()

Page({
    data: {
        baseUrl: '',
        selectedPhoto: null,
        selectedClothes: null,
        isGenerating: false,
        resultPath: ''
    },

    onLoad() {
        this.setData({
            baseUrl: app.globalData.baseUrl
        })
    },

    onShow() {
        // 每次显示时从全局获取最近选择的相片和衣服
        if (app.globalData.selectedPhoto) {
            this.setData({ selectedPhoto: app.globalData.selectedPhoto })
        }
        if (app.globalData.selectedClothes) {
            this.setData({ selectedClothes: app.globalData.selectedClothes })
        }

        // 如果没有选择照片，尝试获取用户的默认的一张全身照填充
        if (!this.data.selectedPhoto && app.globalData.userId) {
            this.fetchDefaultPhoto()
        }
    },

    fetchDefaultPhoto() {
        app.request(`/photos/user/${app.globalData.userId}`).then(res => {
            if (res && res.length > 0) {
                // 查找有的是默认相片或是第一张
                const defaultPhoto = res.find(p => p.is_default === 1) || res[0];
                this.setData({ selectedPhoto: defaultPhoto })
            }
        }).catch(err => console.log(err))
    },

    selectPhoto() {
        wx.switchTab({
            url: '/pages/profile/profile',
        })
    },

    selectClothes() {
        // 跳转到首页衣柜进行点选
        wx.switchTab({
            url: '/pages/index/index',
        })
    },

    generateTryOn() {
        if (!this.data.selectedPhoto || !this.data.selectedClothes || this.data.isGenerating) return;

        this.setData({ isGenerating: true, resultPath: '' })

        app.request('/tryon/', 'POST', {
            user_id: app.globalData.userId,
            photo_id: this.data.selectedPhoto.id,
            clothes_id: this.data.selectedClothes.id
        }).then(res => {
            this.setData({
                isGenerating: false,
                resultPath: res.result_path
            })
        }).catch(err => {
            this.setData({ isGenerating: false })
        })
    }
})
