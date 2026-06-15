# Execution Process

## 过程

1. 对照接口文档确认三个相关接口：
   - `/data/ads_ind_sycm_speed_category_goods_m`
   - `/data/ads_ind_trade_category_goods_w`
   - `/data/ads_ind_sycm_category_speed_goods_w`
2. 复核本地 raw：
   - 月增速 `monthly_speed_goods.json` 已有 383 行，不是空。
   - 周热销 `weekly_top_goods.json` 是 `code=200,totalNum=0,result=[]`。
   - 周增速没有成功 raw，旧 manifest 记录为 failed。
3. 写入失败测试：
   - `test_entryway_mat_dataapi_plan_uses_latest_completed_week`
   - 失败原因：当前 plan 为 `weekStartDate=2026-06-08`。
4. 修改采集计划：
   - `weekStartDate=2026-06-01`
   - `weekEndDate=2026-06-07`
   - 周热销、周增速、行业关键词 7d 的请求日期同步调整。
5. 运行本地合同测试和 JSON 校验。

## 未执行

真实 DataAPI 网络重跑未在本环境执行。原因是当前工具环境外部网络执行受限；新口径是否有数据需要通过用户本机命令重跑确认。

