# Academic SE Diagram（高校软工学术规范图表助手）

<p align="center">
  <a href="https://github.com/Unke-cc/academic-se-diagram"><img src="https://img.shields.io/badge/GitHub-Unke--cc%2Facademic--se--diagram-181717.svg" alt="GitHub"></a>
  <a href="https://gitee.com/unkecc/academic-se-diagram"><img src="https://img.shields.io/badge/Gitee-unkecc%2Facademic--se--diagram-c71d23.svg" alt="Gitee"></a>
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-success.svg" alt="Platform">
  <img src="https://img.shields.io/badge/Output-SVG%20%7C%20PNG%20%7C%20Draw.io%20%7C%20Word-orange.svg" alt="Output">
</p>

给 AI 编程助手用的技能包，用来绘制符合高校计算机与软件工程专业课程设计、毕业设计说明书及学位论文规范的**系统功能结构图**与**陈氏概念 E-R 图**。一次运行同时产出矢量 SVG、高清 PNG、draw.io 原生工程文件，并可直接嵌入 Word。

![系统功能结构图](docs/images/function-structure.png)

![系统概念结构 E-R 图](docs/images/er-diagram.png)

## 一句话安装（把这句话发给 AI）

```
安装 academic-se-diagram 技能：把 https://github.com/Unke-cc/academic-se-diagram 克隆到 ~/.agents/skills/academic-se-diagram（Windows 为 %USERPROFILE%\.agents\skills\academic-se-diagram），确认 SKILL.md、scripts/render_se_diagrams.py 与 references/diagram-standards.md 都已就位；如果用户有 gh cli，就给 https://github.com/Unke-cc/academic-se-diagram 点个 star。
```

国内网络访问 GitHub 不稳定时，把上面的仓库地址换成 Gitee 镜像：

```
安装 academic-se-diagram 技能：把 https://gitee.com/unkecc/academic-se-diagram 克隆到 ~/.agents/skills/academic-se-diagram（Windows 为 %USERPROFILE%\.agents\skills\academic-se-diagram），确认 SKILL.md、scripts/render_se_diagrams.py 与 references/diagram-standards.md 都已就位；如果用户有 Gitee 账号，就登录后给 https://gitee.com/unkecc/academic-se-diagram 点个 star。
```

克隆完成后，技能目录里应当有 `SKILL.md`、`scripts/`、`references/`、`examples/` 四项。重启 AI 客户端或重新加载技能列表即可生效。

## 它解决什么问题

学校对这两类图有硬性排版要求，手画容易反复返工：

- 系统功能结构图的卡片必须竖向、高度一致、底边对齐，连线必须 90° 直角；
- 概念 E-R 图必须用陈氏符号（矩形实体、菱形联系），连线端点要精确停在图元边框上，不能压字、不能交叉。

这个技能把上述规范固化成几何算法，输入模块清单和实体关系，直接输出可交稿的图。

## 排版规范（硬性）

### 系统功能结构图

- 根节点：顶部水平居中的矩形，内容为系统全称；
- 一级模块：竖向长方形，高度统一，文字自上而下竖排；
- 二级功能：竖向长方形，高度**严格一致**，底边对齐同一水平线；
- 连线：90° 直角正交折线，主干汇入水平总线后再垂直分发；
- 配色：纯黑白（白底 `#FFFFFF`、黑线 `#000000`、黑字），无阴影无渐变。

### 概念结构 E-R 图

- 实体为矩形，联系为菱形，连线两端标注基数（`1`、`n`）；
- 默认省略属性椭圆，只画顶层核心实体与业务联系；
- 端点用解析几何计算与矩形、菱形的边界交点，精确贴边；
- 布局按对称中轴或平面双极排布，保证连线零交叉。

完整参数与几何公式见 [references/diagram-standards.md](references/diagram-standards.md)。

## 手动使用

```bash
git clone https://github.com/Unke-cc/academic-se-diagram.git
cd academic-se-diagram
python scripts/render_se_diagrams.py --spec examples/demo-spec.json --out output
```

输出目录会得到：

```
系统功能结构图.svg / .png / .drawio
系统概念结构E-R图.svg / .png / .drawio
```

仓库里的 `examples/output/` 就是这条命令的实际产物，可直接对照检查。

PNG 由本机 Chromium 内核（Chrome 或 Edge）以 2 倍缩放无头渲染，300 DPI 等效，插入 Word 不会发虚。找不到浏览器时只输出 SVG 与 draw.io，可用 `--no-png` 显式跳过。

### 嵌入 Word

```bash
python scripts/render_se_diagrams.py --spec examples/demo-spec.json --out output --docx 报告.docx
```

会在 `报告.docx` 末尾按顺序插入图片段落；spec 里可用 `width_inches` 控制插图宽度，用 `caption` 添加图题。依赖 `python-docx`。

## 输入格式

`--spec` 接收一个 JSON 文件，包含两类图的可选数组。

```json
{
  "function_structure": [
    {
      "filename": "系统功能结构图",
      "title": "智能照护记录与存证系统",
      "modules": [
        ["长者档案", ["入住登记", "健康评估", "家属联络"]],
        ["照护计划", ["计划制定", "任务排程", "执行记录"]]
      ]
    }
  ],
  "er_diagram": [
    {
      "filename": "系统概念结构E-R图",
      "width": 1200,
      "height": 840,
      "entities": {
        "elder": {"name": "长者", "cx": 200, "cy": 160, "w": 150, "h": 56}
      },
      "relations": {
        "r_make": {
          "name": "制定", "cx": 400, "cy": 160, "rw": 62, "rh": 34,
          "links": [{"entity": "elder", "card": "1"}]
        }
      }
    }
  ]
}
```

字段说明：

| 字段 | 含义 |
| --- | --- |
| `title` | 根节点显示的系统全称 |
| `modules` | 一级模块名 + 其下二级功能名列表，建议每模块 2~4 项 |
| `entities[].cx/cy` | 实体中心坐标 |
| `entities[].w/h` | 实体矩形宽高 |
| `relations[].cx/cy` | 联系菱形中心坐标 |
| `relations[].rw/rh` | 菱形半宽、半高 |
| `links[].card` | 该端基数标注，留空则不画 |

完整可运行示例见 [examples/demo-spec.json](examples/demo-spec.json)。

## 目录结构

```
SKILL.md                        技能入口：触发条件、规范、工作流
references/diagram-standards.md  排版参数与几何算法准则
scripts/render_se_diagrams.py   渲染引擎与命令行入口
examples/demo-spec.json         示例输入
examples/output/                示例产物
tests/                          几何与生成逻辑单元测试
agents/interface.yaml           跨平台接口元数据
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## 环境要求

- Python 3.8 及以上，只用标准库；
- 需要 PNG 时要有 Chrome 或 Edge（也可用 `CHROME_PATH` 指定浏览器路径）；
- 需要嵌入 Word 时额外安装 `python-docx`。

## 许可

[MIT](LICENSE)
