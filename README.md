# 无线电干扰源的快速自动定位与清除

2026 年高教社杯全国大学生数学建模竞赛 B 题

机器狗在半径 1800 m 的圆域内逐频道搜索干扰源。测向机给出带有 ±1° 误差的方位角，光学设备只能在 20 m 内完成精确定位。搜索算法需要确定检测点、根据多次测向结果选择清除位置，并在干扰源数量未知的情况下判断何时结束搜索。

[技术报告预览](tex/README.md) · [赛题与接口约束](PROBLEM.md) · [算法推导与验证](DEVELOPMENT.md) · [LaTeX 源稿](tex/report.tex) · [组委会原题](https://www.mcm.edu.cn/html_cn/node/27b6e148f8113f09b0269f64a02629fb.html)

## 方法与结果

每个频道至多对应一个干扰源。全向源搜索采用七站布局，圆心设一站，另六站均匀分布在半径 1200 m 的同心圆上。目标圆域内任意位置到最近检测点的距离最大为 **968.902 m**，小于最小有效接收半径 1000 m。因此，某频道在七站均无信号时，可以排除该频道。已检测到信号的频道须等模拟器确认清除成功后才能结束处理。

![七站布局与目标到最近检测点的距离上界](figures/q3_v10.svg)

*图 1　全向源搜索。左图中 G 位于相邻两站夹角的平分线与目标圆周的交点。右图给出沿该方向移动时，最近站距随径向位置的变化。*

| 任务 | 计算条件 | 结果与适用范围 |
| --- | --- | --- |
| [交会定位](figures/q1_geometry.svg) | 案例 C，前三次测量，误差界 ±1° | 以最长边中点为目标时，最远顶点距该点 21.52 m。改用最小覆盖圆圆心后降至 17.12 m，满足光学定位条件。 |
| [第二站选取](figures/q2_safe_region.svg) | 全向源，前向和横向各偏移 500 m | 直线步长 707.107 m。该步长下允许的最大偏角为 68.295°，选用 45°。 |
| [定向源搜索](figures/q4_21points.svg) | 21 个主扫描点，接收半径按 1000 m 计算 | 101,765 个网格点和 3,600 个圆周样点的最大方位空隙均为 179.7709°。该结果限于所检样点。 |

## 运行与验证

在仓库根目录执行以下命令。数值计算和单元测试仅使用 Python 标准库，验证环境为 Python 3.14.7。

```bash
python demo_q1.py --error 1
python check_layouts.py
python -m unittest -v
```

| 入口 | 输入 | 输出 |
| --- | --- | --- |
| [demo_q1.py](demo_q1.py) | 三组固定观测，`--error` 指定角度误差界 | 案例 A、B 的定位区域顶点、直径、覆盖判定与最小覆盖圆，以及案例 C 的逐次测量结果 |
| [check_layouts.py](check_layouts.py) | 第二站的位移、七站布局和 21 个主扫描点的坐标 | 允许偏角、七站覆盖半径、方位空隙及超过 180° 的样点数 |
| [test_geometry.py](test_geometry.py) | 几何算例、矛盾观测、跨零度测向和检测点布局 | 各项测试的通过状态及失败位置 |

`--error 1` 对应题设的 ±1°。省略该参数时，程序采用竞赛初期的 ±1.01°，其中 0.01° 为读数舍入余量。自定义观测的输入格式和函数返回值见[交会定位接口](DEVELOPMENT.md#geometry)。

## 图件与报告

六张说明图与三组案例图均使用 XeLaTeX、TikZ 和 PGFPlots 绘制。TeX 环境需要安装 CTeX、newtx、standalone、booktabs、geometry、caption 和 fancyhdr。Python 通过 PyMuPDF 将矢量图导出为 SVG。

```bash
python -m pip install "PyMuPDF>=1.25"
python render_figures.py
python demo_q1.py --error 1 --plot
```

[render_figures.py](render_figures.py) 编译报告与[图集](tex/figures.tex)，更新五页[报告预览](tex/preview/)和 [figures/](figures/) 中的六张 SVG。编译文件位于 `.work/latex/`。`--plot` 将三个演示案例分别导出到 `.work/case_A.svg`、`.work/case_B.svg` 和 `.work/case_C.svg`。图形源文件位于 [tex/diagrams/](tex/diagrams/)。

## 材料来源

[第一问的七个几何函数](q1_geometry.py)和三组算例输入来自竞赛期间的程序。团队在建模与数值求解中使用了 GPT 辅助。第二至第四问的几何核对程序、单元测试和技术报告根据留存材料在赛后整理。仓库未收录第二至第四问的原始程序、参赛论文及正式测试日志，无法据此复算正式清除率和平均耗时。
