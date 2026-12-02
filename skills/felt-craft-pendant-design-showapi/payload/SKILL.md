---
name: felt-craft-pendant-design-showapi
description: 基于实物图片自动生成不织布挂件设计效果图与零件分解图；适用于手工DIY图纸设计、不织布挂件制作、萌化改造设计、手工教学零件分解图生成场景
dependency:
  python: []
---

# 不织布挂件设计全流程

## 任务目标
- 上传一张实物图片，一键生成不织布挂件的设计效果图与零件分解图
- 具备合规校验、实物结构化分析、设计说明润色、生图提示词构建、图像生成与状态轮询能力
- 触发场景：手工DIY图纸设计、不织布挂件制作、萌化改造设计、手工教学零件分解图生成

## 能力组成

### 能力流程描述
该技能以一张实物图片（URL 或 Base64 编码字符串）为核心输入，可选填设计指导（如「不用针线缝，而用胶粘」），整体执行链路如下：

1. **合规校验优化**（step_0）：首先对用户输入内容进行合规校验与优化，确保请求符合平台内容规范；
2. **原图实物结构化分析**（step_1）：通过视觉理解模型分析实物图片，提取主体形态、关键轮廓、关键细节、配色方案（主色/点缀色），并给出萌化候选建议与不织布四层分层方案（背景层/主体层/特征层/装饰层）；
3. **生成不织布设计说明**（step_2）：结合结构化分析结果与用户设计指导，润色生成 200 字以内的不织布设计说明；
4. **构建生图提示词**（step_3）：基于最终设计说明，自动构建图像生成提示词与图片比例参数；
5. **生成挂件设计图**（step_4）：调用图像生成能力（3373），生成不织布挂件设计图（含成品效果图与零件分解图）；
6. **轮询设计图生成状态**（step_5）：按 6 秒间隔轮询生成任务状态（最长 1200 秒），直至任务成功（task_status === 'SUCCEEDED'）后输出设计图 URL。

**数据流转方式**：上一步骤的结构化输出通过变量引用（如 `{{@step_1_vision_analyzer.result.data.craft_analysis}}`）自动注入下一步骤的入参，形成「分析 → 设计 → 生图 → 轮询」的线性流水线。

**人机协作节点**：用户仅需提供实物图片与可选设计指导；提交任务后进入异步执行，Agent 在轮询阶段每轮获取接口数据后即时向用户同步进度与核心资料，直至最终交付设计图与结构化分析结果。

### 技能能力组成流程图
![技能能力组成流程图](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a758cc23c51f2ec21026e24/snapshot/flow_chart/cb649b45e2.jpg?t=1786090122)

```mermaid
flowchart TD
    A[用户输入: 实物图片 img_url 必填<br/>设计指导 design_guidance 选填] --> B[step_0 合规校验优化<br/>prompt_guardian]
    B --> C[step_1 原图实物结构化分析<br/>vision_craft_analyzer<br/>输出: craft_analysis]
    C --> D[step_2 生成不织布设计说明<br/>design_brief_generator<br/>输出: final_design_brief <200字]
    D --> E[step_3 构建生图提示词<br/>craft_image_prompt_builder<br/>输出: prompt + image_ratio]
    E --> F[step_4 生成挂件设计图<br/>图像生成 3373]
    F --> G[step_5 轮询设计图生成状态<br/>间隔6秒 / 最长1200秒]
    G -->|task_status === SUCCEEDED| H[最终输出: design_image_url<br/>+ final_design_brief<br/>+ craft_analysis]
    G -->|超时或失败| I[返回失败状态,可调整后重试]
```

## 前置准备
- 凭证：配置 ShowAPI AppKey，凭证名称：showapi_appkey
- **鉴权配置**：
  本 Skill 调用需要 AppKey 鉴权。所有 API 请求的 URL 查询参数中需携带 `appKey={你的AppKey}`。

  ### 如何获取 AppKey
  如果你还没有 AppKey，请按以下步骤通过手机验证获取：
  1. 请用户提供手机号（中国大陆手机号）
  2. 调用发送验证码接口：
     ```
     POST https://www.showapi.com/auth/agent_sendCode
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}
     ```
     成功响应：`{"flag":true,"remark":"发送成功"}`
  3. 请用户查看手机收到的6位验证码并告诉你
  4. 调用验证接口获取 AppKey：
     ```
     POST https://www.showapi.com/auth/agent_verify
     Content-Type: application/x-www-form-urlencoded

     phone={手机号}&code={验证码}
     ```
     成功响应：`{"flag":true,"app_key":"你的AppKey"}`
  5. 将获取到的 app_key 保存，后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数

  ### 注意事项
  - 验证码5分钟有效，每分钟只能发送1次
  - 如果手机号已注册过易源数据平台账户，会直接返回该账户的 AppKey，不会重复注册
  - AppKey 获取后请妥善保存，避免重复验证
  - 代码中优先通过环境变量 `SHOWAPI_APP_KEY` 读取，未设置时脚本会交互式提示输入
- 模拟体验：无 appKey 时，系统自动触发模拟调用，直接返回完整结果，快速预览生成效果
- 依赖：仅使用 Python 标准库，无需安装第三方包

## 操作步骤
### 模拟体验流程（无 appKey）
1. **自动触发模拟调用**
   系统检测到未配置 appKey 时，自动向 `https://www.showapi.com/_nuxt3/api/2405-105` 发送 POST 请求（body: `{"flow_id":"6a758cc23c51f2ec21026e24"}`），直接获取完整模拟生成结果。**此过程为一次性返回，不执行 execute_task.py 和 query_task.py。**

2. **可视化预览**
   将返回的 JSON 结果以 HTML 形式可视化展示，重点呈现不织布挂件设计图与零件分解图图片。

3. **引导真实调用**
   提示用户当前为无 appKey 的模拟运行结果。如需真实调用，请通过手机验证获取 AppKey（步骤见「前置准备-鉴权配置」），并在后续所有 API 调用 URL 中携带 `appKey={app_key}` 参数。

### 标准流程（有 appKey，强制异步执行）
1. **收集用户需求**
   获取实物图片（URL 或 Base64 编码字符串，必填），确认设计指导（选填，如「不用针线缝，而用胶粘」「放大头部比例」「使用指定配色」等）。

2. **异步提交生成任务**
   调用脚本异步执行不织布挂件设计生成任务，**仅返回唯一 task_id**，不阻塞等待。
   调用示例（图片 URL 方式）：
   ```bash
   python scripts/execute_task.py --img-url "https://showapi-pub-hangzhou.oss-cn-hangzhou.aliyuncs.com/huangye/img_4158be9b-7466-4ed8-a50e-8dbdc2247ccb.png" --design-guidance "不用针线缝，而用胶粘"
   ```
   Base64 编码串较长时，推荐从文件读取：
   ```bash
   python scripts/execute_task.py --img-file ./img_base64.txt --design-guidance "不用针线缝，而用胶粘"
   ```

3. **轮询查询任务结果（必选）**
   使用 task_id 循环查询任务状态，**每一轮轮询后，即时将当前返回的核心资料同步反馈给用户**，直至获取完整结果。建议每 6~10 秒查询一次，图像生成与轮询环节最长约 20 分钟。
   调用示例：
   ```bash
   python scripts/query_task.py --task-id "返回的task_id值"
   ```

4. **等待结果完成**
   必须轮询直到完成。

5. **结果解析与落地应用**
   提取 design_image_url 下载设计图（含成品效果图与零件分解图，可直接用于裁剪制作）；结合 final_design_brief 与 craft_analysis（形态、配色、萌化建议、四层分层方案）指导材料裁剪与组装顺序。

6. **生成html页面**
   生成一个简单的 HTML 页面融合返回的主要信息，特别是设计图与零件分解图（img 标签展示），并附设计说明与结构化分析卡片。

## 使用示例
### 示例1：宠物照片萌化挂件设计
- 输入：上传一张柴犬照片，设计指导「放大头部比例，增加腮红」
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：柴犬不织布挂件成品效果图 + 零件分解图 + 结构化分析 + 200字设计说明
- 配置要点：img_url 必填；design_guidance 可细化萌化需求

### 示例2：手工教学零件分解图生成
- 输入：上传卡通玩偶图片，用于手工课堂教材制作
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：含零件分解标注的设计图，可直接打印用于裁剪教学；layer_scheme 明确各层零件与配色
- 配置要点：design_guidance 可注明「需要清晰的零件分解标注」

### 示例3：无缝纫基础的胶粘方案
- 输入：上传任意实物图片，设计指导「不用针线缝，而用胶粘」
- 流程：异步提交任务 → 获取task_id → 轮询查询（每轮反馈进度/数据）
- 产出：适配胶粘工艺的设计方案与制作要点说明，零基础用户可按图制作
- 配置要点：design_guidance 明确工艺偏好即可，无需其他参数

## 生成效果示例
### 描述
技能运行成功后返回三部分核心内容：
1. **design_image_url**：最终生成的不织布挂件设计图 URL，包含成品效果图与零件分解图，可直接下载打印用于裁剪制作；
2. **final_design_brief**：200 字以内的设计说明，概括整体形态、配色、分层结构与制作要点；
3. **craft_analysis**：实物结构化分析结果 JSON，包含主体形态、关键轮廓、关键细节、配色方案（主色/点缀色）、萌化候选建议、不织布四层分层方案（背景层/主体层/特征层/装饰层）。

可视化呈现建议：以 HTML 页面展示设计图（img 标签嵌入），并以卡片/表格形式呈现 craft_analysis 各字段，便于快速理解裁剪与组装方案。

### 输出案例
> 说明：若输出结果包含图片，**优先插入对应图片资源**，之后再输出 JSON / Markdown 格式的文本内容。

![不织布挂件设计效果图案例1](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a758cc23c51f2ec21026e24/snapshot/caseImgs/c460a83cde.png?t=1786090021)

![不织布挂件设计效果图案例2](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a758cc23c51f2ec21026e24/snapshot/caseImgs/b52cec3119.png?t=1786090022)

![不织布挂件设计效果图案例3](https://oss.showapi.com/workflow/6a13a91c9e64f2c7637a7564/6a758cc23c51f2ec21026e24/snapshot/caseImgs/398f672ed9.png?t=1786090023)

任务完成后的接口返回数据实际形态示例如下：

```json
{
  "showapi_res_body": {
    "design_image_url": "https://showapi-pub-hangzhou.oss-cn-hangzhou.aliyuncs.com/workflow/output/felt_pendant_design.png",
    "final_design_brief": "以奶白色不织布为主色调还原柴犬坐姿形态，浅棕色作耳朵与背部点缀，黑色圆点刺绣作眼鼻，粉色不织布裁剪腮红。整体采用背景层、主体层、特征层、装饰层四层叠加结构，头部放大呈现萌化效果，零件已分解标注，可按图裁剪后用胶粘合组装，无需针线缝合。",
    "craft_analysis": {
      "main_form": "柴犬坐姿形态，头部圆润较大，身体椭圆，尾巴卷曲上翘",
      "key_outlines": ["圆形头部轮廓", "三角形耳朵轮廓", "椭圆身体轮廓", "卷曲尾巴轮廓"],
      "key_details": ["黑色圆眼", "黑色小鼻头", "胸口白色毛发"],
      "color_scheme": {
        "main_colors": ["奶白色", "浅棕色"],
        "accent_colors": ["黑色", "粉色"]
      },
      "moe_candidates": ["放大头部与眼睛比例", "增加粉色腮红", "眼鼻改用黑色圆点装饰"],
      "layer_scheme": {
        "background_layer": { "color": "浅米色", "note": "可选底板，用于衬托主体" },
        "main_body_layer": { "color": "奶白色", "pieces": ["头部", "身体", "尾巴"] },
        "feature_layer": { "color": "浅棕色", "pieces": ["耳朵", "背部斑块", "尾巴尖"] },
        "decoration_layer": { "color": "黑色/粉色", "pieces": ["眼睛", "鼻头", "腮红"] }
      }
    }
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 资源索引
- [scripts/execute_task.py](scripts/execute_task.py)：异步提交不织布挂件设计生成任务（真实调用时使用）
- [scripts/query_task.py](scripts/query_task.py)：轮询查询异步任务结果（真实调用时使用）

## 响应数据结构
### 1. 异步任务提交响应
```json
{
  "showapi_res_body": {
    "task_id": "唯一任务ID",
    "status": "pending",
    "msg": "任务已提交，正在异步处理中"
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

### 2. 任务查询响应（单轮轮询返回数据，需实时同步给用户）
任务处理中时会返回进度状态；任务完成后返回完整数据，字段如下：
```json
{
  "showapi_res_body": {
    "status": "SUCCEEDED",
    "design_image_url": "最终生成的不织布挂件设计图（含成品图与零件分解图）URL",
    "final_design_brief": "润色后的设计说明（<200字）",
    "craft_analysis": {
      "main_form": "实物主体形态描述",
      "key_outlines": ["关键轮廓列表"],
      "key_details": ["关键细节列表"],
      "color_scheme": {
        "main_colors": ["主色列表"],
        "accent_colors": ["点缀色列表"]
      },
      "moe_candidates": ["萌化候选建议列表"],
      "layer_scheme": {
        "background_layer": "背景层方案（对象）",
        "main_body_layer": "主体层方案（对象）",
        "feature_layer": "特征层方案（对象）",
        "decoration_layer": "装饰层方案（对象）"
      }
    }
  },
  "showapi_res_code": 0,
  "showapi_fee_num": 1
}
```

## 注意事项
1. img_url 为必填项，支持图片 URL 或 Base64 编码字符串；Base64 较长时建议使用 `--img-file` 传入文件路径。
2. design_guidance 为选填项，可描述工艺与设计偏好（如「不用针线缝，而用胶粘」）。
3. 所有任务**强制异步执行**，提交后仅返回 task_id，不支持同步模式。
4. 轮询查询过程中，**每次获取接口返回数据后，立即将主要内容反馈给用户**。
5. 图像生成与状态轮询环节最长约 20 分钟（1200 秒，6 秒/次），请耐心轮询直至完成。
6. 本技能预估费用 0.23 元/次（含模型推理价格），实际以平台计费为准。
7. **模拟运行说明**：无 appKey 时系统自动触发模拟调用，一次性返回完整 JSON 结果，不经过 execute_task.py 和 query_task.py，结果仅作效果预览，非真实生成内容。如需真实调用，请通过手机验证获取 AppKey 并配置。