App({
  globalData: {
    userInfo: null,
    userId: null, 
    // 开发环境本地后端地址
    baseUrl: 'http://127.0.0.1:8000'
  },

  onLaunch() {
    // 模拟登录/静默获取用户标识
    this.login();
  },

  login() {
    const that = this;
    // 开发阶段使用模拟 openid
    const mockOpenId = "test_user_001"; 
    
    this.request('/users/', 'POST', {
      openid: mockOpenId,
      style_preference: 'casual'
    }).then(res => {
      console.log("Login success:", res);
      that.globalData.userId = res.id;
      that.globalData.userInfo = res;
      
      // 通知可能已加载的页面
      if (this.userInfoReadyCallback) {
        this.userInfoReadyCallback(res)
      }
    }).catch(err => {
      console.error("Login failed:", err);
    });
  },

  // 封装统一下载/请求方法
  request(url, method = 'GET', data = {}) {
    return new Promise((resolve, reject) => {
      wx.request({
        url: this.globalData.baseUrl + url,
        method: method,
        data: data,
        header: {
          'content-type': 'application/json' 
        },
        success(res) {
          if (res.statusCode >= 200 && res.statusCode < 300) {
            resolve(res.data);
          } else {
            // 简单错误处理
            wx.showToast({
              title: res.data.detail || '请求失败',
              icon: 'none'
            });
            reject(res);
          }
        },
        fail(err) {
          wx.showToast({
            title: '网络错误',
            icon: 'none'
          });
          reject(err);
        }
      });
    });
  }
})
