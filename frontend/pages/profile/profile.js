const app = getApp()

Page({
    data: {
        baseUrl: '',
        userId: null,
        photos: []
    },

    onLoad() {
        this.setData({
            baseUrl: app.globalData.baseUrl,
            userId: app.globalData.userId
        })
    },

    onShow() {
        if (app.globalData.userId) {
            this.setData({ userId: app.globalData.userId })
            this.fetchPhotos()
        }
    },

    fetchPhotos() {
        app.request(`/photos/user/${this.data.userId}`).then(res => {
            this.setData({ photos: res })
            // 同步全局变量
            const defaultP = res.find(p => p.is_default === 1) || res[0];
            app.globalData.selectedPhoto = defaultP;
        })
    },

    uploadPhoto() {
        wx.chooseMedia({
            count: 1,
            mediaType: ['image'],
            sourceType: ['album', 'camera'],
            success: (res) => {
                const tempFilePath = res.tempFiles[0].tempFilePath;
                wx.showLoading({ title: '上传中' })

                wx.uploadFile({
                    url: app.globalData.baseUrl + '/photos/upload',
                    filePath: tempFilePath,
                    name: 'file',
                    formData: {
                        'user_id': this.data.userId.toString()
                    },
                    success: (uploadRes) => {
                        wx.hideLoading()
                        if (uploadRes.statusCode === 200) {
                            wx.showToast({ title: '上传成功' })
                            this.fetchPhotos()
                        }
                    },
                    fail: () => {
                        wx.hideLoading()
                        wx.showToast({ title: '网络错误', icon: 'none' })
                    }
                })
            }
        })
    },

    choosePhoto(e) {
        const item = e.currentTarget.dataset.item;

        wx.showLoading({ title: '选用中' })
        // 静默将其设为默认底图，确保下次进来还是用这个
        app.request(`/photos/${item.id}/set-default?user_id=${this.data.userId}`, 'PUT').then(() => {
            wx.hideLoading()

            // 更新当前列表与全局标识
            this.fetchPhotos()
            app.globalData.selectedPhoto = item;

            wx.showToast({
                title: '已选定底图',
                icon: 'success',
                duration: 800
            });

            // 延迟跳转回试衣间页
            setTimeout(() => {
                wx.switchTab({
                    url: '/pages/tryon/tryon'
                });
            }, 800);

        }).catch(() => {
            wx.hideLoading()
            wx.showToast({ title: '操作失败', icon: 'none' })
        })
    },

    deletePhoto(e) {
        const photoId = e.currentTarget.dataset.id;
        wx.showModal({
            title: '确认删除',
            content: '是否删除这张底图？',
            success: (res) => {
                if (res.confirm) {
                    wx.showLoading({ title: '删除中' })
                    app.request(`/photos/${photoId}?user_id=${this.data.userId}`, 'DELETE').then(() => {
                        wx.hideLoading()
                        wx.showToast({ title: '已删除' })
                        this.fetchPhotos()
                    }).catch(() => {
                        wx.hideLoading()
                    })
                }
            }
        })
    }

})
