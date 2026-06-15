# Gap To Target

差距：

- `rawTraceCoverageRate = 0.8113`，低于目标 0.90。

原因：

- scene/opportunity/action 等派生卡能追到 Content OS artifact，但不是每张卡都能直接追到 raw line。
- 部分 action target object 是 action matrix 中的对象引用，还没有回填到 raw shelf/product 行。

影响：

- 不阻塞 E2E-5 导出，因为 open_llm_wiki 可以消费 artifact-level sourceRef。
- 会影响后续点击回溯到 raw 数据的完整性。

风险：

- 若业务方要求每个动作卡都能直接定位原始货架/内容/评论行，需要补 mapping。
