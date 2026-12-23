# 葵 Live2D-like Avatar (WebGL Art Mesh Studio)

用一张动漫立绘拆零件做成的单文件 **WebGL Live2D 风交互查看器**：支持 Art Mesh 网格变形、2.5D 转头 Warp Deformer、旋转变形器、颈部 Glue 防裂、眼白 Clipping Mask 视线追踪、多段弹簧物理演算、14 种表情、16 种全身与互动动作、实时「あいうえお」音频唇形同步，以及乗算色 / スクリーン色光影调节。

## 做法
1. **立绘**：葵的动漫形象（黑长直、红色针织外套、米色毛衣、藏青阔腿裤）。
2. **拆零件**：Google Flow Agent 模式 + Nano Banana 3，一次性生成同画布透明零件图（后发、脸、双眼、眉毛、鼻子、嘴、腮红、刘海、侧发、毛衣、外套、双臂、裤子、张嘴/闭眼差分），见 `parts/`。
3. **WebGL 单文件查看器**：源码模板在 `src/viewer.html`，运行 `python3 build.py` 打包为自包含单文件 `index.html`（零外部依赖，直接用浏览器打开即可）。

## 已实现的 Live2D 核心机制
- **Art Mesh & Warp Deformer**：每个零件细分三角网格，基于球面深度与四隅双线性插值实现立体 2.5D 转头（`Angle X / Y`），不再有纸片感；支持一键开启网格线框调试。
- **Rotation Deformer & Glue**：腰部/颈部/双肩旋转变形器层级联动，颈部顶点自动与头部平滑粘合（Glue），大幅歪头/鞠躬/转头时颈部无裂缝。
- **Clipping Mask 眼部系统**：启动时自动将双眼拆分出白眼遮罩（Sclera Mask）、瞳孔虹膜、高光与睫毛框，并将闭眼差分左右拆分，实现不溢出的视线追踪、瞳孔缩放、高光物理摇曳、独立眨眼/Wink、半眼/犯困上眼睑遮罩。
- **确定性描画顺（Draw Order）**：严格按图层队列在 WebGL 中渲染，彻底修复此前摸摸头后眼睛掉到脸后面的层级问题。
- **多段弹簧物理（Physics & 延迟追従）**：刘海、侧发、两段式后发、针织外套下摆、眼部高光与摸摸头弹性回弹均由阻尼弹簧驱动，支持微风开关。
- **14 种表情 & 16 种动作**：含微笑、害羞、惊讶、生气、困扰、半眼/ジト目、犯困、泪目、爱心眼、星星眼、晕眩、流汗青脸、吐舌；摸摸头（可直接点击/揉搓头顶）、Wink、歪头、点头、摇头、鞠躬、挥手、跳跃、走路、跳舞、唱歌、大笑、飞吻、睡/醒、后仰、前倾。
- **实时唇形同步（Lip Sync）**：内置「あ・い・う・え・お」母音口型变形，支持 Web Speech 试说、麦克风实时驱动，以及**直接上传本地 `irodori-cpu` 生成的 WAV/MP3 音频**实时同步口型。
- **乗算色・スクリーン色光影 & 部件切换**：日光/黄昏/月夜/樱粉/复古光影预设、发色与外套调色、绿幕 OBS 背景、外套/眼镜/发卡开关。

## 本地 TTS 与音频同步
葵的日语声音由本地 `irodori-cpu` 生成（固定音色、PDD4 模型 + int8 量化 + Fast Decoder，纯本地 CPU 运行）。打开右侧 **Live2D 面板 → 进阶/唇形 → 载入 TTS 音频**，即可直接用生成的 WAV/MP3 实时驱动葵的母音口型。

## 更新零件资产后重新打包
当使用 Google Flow Agent 更新或新增 `parts/` 中的零件图（例如补齐右侧发束 `sidehair_right.webp`、独立拆分的 `eye_l_sclera / eye_l_iris / eye_l_lash` 或独立闭眼 `eye_closed_l / eye_closed_r`）后，运行：

```bash
# 从 parts/ 重新裁剪并打包为单文件 index.html
python3 build.py --from-parts

# 仅修改 src/viewer.html 代码时，保留当前高分辨率内嵌图片重新生成 index.html
python3 build.py
```
