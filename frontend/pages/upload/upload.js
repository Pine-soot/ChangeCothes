const app = getApp()

Page({
    data: {
        tempImagePath: '',
        isAnalyzing: false,
        uploadResult: null
    },

    chooseImage() {
        wx.chooseMedia({
            count: 1,
            mediaType: ['image'],
            sourceType: ['album', 'camera'],
            success: (res) => {
                const tempFilePath = res.tempFiles[0].tempFilePath
                this.setData({
                    tempImagePath: tempFilePath,
                    uploadResult: null
                })
            }
        })
    },

    uploadAndAnalyze() {
        if (!this.data.tempImagePath || !app.globalData.userId) return;

        this.setData({ isAnalyzing: true })

        // 使用 wx.uploadFile 因为我们需要发送 Multipart/form-data
        wx.uploadFile({
            url: app.globalData.baseUrl + '/clothes/upload',
            filePath: this.data.tempImagePath,
            name: 'file',
            formData: {
                'user_id': app.globalData.userId.toString()
            },
            success: (res) => {
                this.setData({ isAnalyzing: false })
                if (res.statusCode === 200) {
                    const data = JSON.parse(res.data)
                    this.setData({
                        uploadResult: data
                    })
                    wx.showToast({ title: '入库成功' })
                } else {
                    wx.showToast({ title: '解析失败', icon: 'none' })
                }
            },
            fail: (err) => {
                this.setData({ isAnalyzing: false })
                wx.showToast({ title: '网络错误', icon: 'none' })
                console.error("Upload Error:", err)
            }
        })
    },

    resetUpload() {
        this.setData({
            tempImagePath: '',
            isAnalyzing: false,
            uploadResult: null
        })
    }

})
