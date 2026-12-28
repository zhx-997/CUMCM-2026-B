# 无线电干扰源的快速自动定位与清除

2026 年高教社杯全国大学生数学建模竞赛 B 题 · [组委会原题](https://www.mcm.edu.cn/html_cn/node/27b6e148f8113f09b0269f64a02629fb.html)

机器狗在半径 1800 m 的圆域内逐频道搜索干扰源。测向机的角度误差为 ±1°，光学设备的作用距离为 20 m。模型根据方位观测确定清除点，并用测站的空间分布判断搜索范围是否完整。

**[打开交互演示](https://zhx-997.github.io/CUMCM-2026-B/)**　 [技术报告](tex/README.md)　 [赛题与接口](PROBLEM.md)　 [算法推导](DEVELOPMENT.md)　 [LaTeX 源稿](tex/report.tex)

<a href="https://zhx-997.github.io/CUMCM-2026-B/#coverage">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="figures/q3_v10.svg">
    <img src="docs/motion/coverage.svg" alt="七站巡测动画。机器狗从圆心依次移动到六个外圈检测点，单频道累计覆盖率由 30.86% 增至 100%。点击进入交互演示。">
  </picture>
</a>

*单频道巡测示意。红线表示移动路线，蓝色表示已检测的区域。覆盖率按各站接收圆盘的并集与目标圆域的交集面积计算，重叠部分只计一次。*

## 算法演示与计算结果

四段动画均可暂停、调速和逐步查看。在第二问和第四问中，拖动图内的红色指针可改变偏角或发射朝向。

| 交互演示 | 观察内容 | 计算结果 |
| --- | --- | --- |
| [01　交会定位](https://zhx-997.github.io/CUMCM-2026-B/#localization) | 案例 C 的五次测向，第三次观测后比较两个清除点 | 最长边中点至最远顶点为 21.52 m，改用最小覆盖圆圆心后降至 17.12 m，满足光学定位条件。 |
| [02　第二站选取](https://zhx-997.github.io/CUMCM-2026-B/#station) | 固定步长为 707.107 m，改变相对首次示向的偏角 | 允许偏角上限为 68.295°。选取 45° 时，前向和横向位移各为 500 m。 |
| [03　七站覆盖](https://zhx-997.github.io/CUMCM-2026-B/#coverage) | 点击测站，比较每一步的新增覆盖面积 | 全域内任意位置到最近测站的距离最大为 **968.902 m**，小于最小接收半径 1000 m。 |
| [04　定向源搜索](https://zhx-997.github.io/CUMCM-2026-B/#directional) | 旋转圆域东端的定向源，观察接收站切换 | 21 站中有 3 站位于该源 1000 m 以内。最大方位空隙为 179.7709°，任一发射朝向至少覆盖一站。 |

全向源搜索采用圆心一站和外圈六站，外圈半径为 1200 m。每个频道至多对应一个源，七站均无信号时可排除该频道。已收到信号的频道须等待模拟器确认清除成功。[七站布点图](figures/q3_v10.svg)标出了覆盖余量最小的位置，计算过程见[第三问推导](DEVELOPMENT.md)。

定向源的朝向未知，距离条件还需结合方位条件。程序另外检查了 101,765 个网格点和 3,600 个圆周样点，两组的最大方位空隙均为 179.7709°。该结果限于所检样点。动画展示几何计算，播放时间与竞赛模拟器耗时无关。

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
| [test_motion.py](test_motion.py) | 四个 SVG 动画的时间轴、标注值和接收站状态 | 核对算例结果及 720 个采样时刻的接收站数 |

`--error 1` 对应题设的 ±1°。省略该参数时，程序采用竞赛初期的 ±1.01°，其中 0.01° 为读数舍入余量。自定义观测的输入格式和函数返回值见[交会定位接口](DEVELOPMENT.md#geometry)。

## 动画生成与本地预览

四段动画使用原生 SVG，浏览器可直接播放。交互页复用同一组文件，支持空格播放或暂停、左右方向键逐步切换。在仓库根目录启动本地 HTTP 服务后，可通过 `http://localhost:8000/` 访问交互页。

```bash
python -m http.server 8000 --bind localhost --directory docs
```

重新生成动画时，[render_motion.py](render_motion.py) 调用现有几何函数与测站坐标，用 Shapely 求圆盘交并面积，再用 drawsvg 写入 [docs/motion/](docs/motion/)。每个圆盘以 4096 边形近似，显示的百分比保留两位小数。全域覆盖结论依据解析距离上界。

```bash
python -m pip install drawsvg==2.4.0 Shapely==2.2.0
python render_motion.py
```

## 静态图件与报告

六张说明图与三组案例图均使用 XeLaTeX、TikZ 和 PGFPlots 绘制。TeX 环境需要安装 CTeX、newtx、standalone、booktabs、geometry、caption 和 fancyhdr。Python 通过 PyMuPDF 将矢量图导出为 SVG。

```bash
python -m pip install "PyMuPDF>=1.25"
python render_figures.py
python demo_q1.py --error 1 --plot
```

[render_figures.py](render_figures.py) 编译报告与[图集](tex/figures.tex)，更新五页[报告预览](tex/preview/)和 [figures/](figures/) 中的六张 SVG。编译文件位于 `.work/latex/`。`--plot` 将三个演示案例分别导出到 `.work/case_A.svg`、`.work/case_B.svg` 和 `.work/case_C.svg`。图形源文件位于 [tex/diagrams/](tex/diagrams/)。

## 材料来源

[第一问的七个几何函数](q1_geometry.py)和三组算例输入来自竞赛期间的程序。团队在建模与数值求解中使用了 GPT 辅助。第二至第四问的几何核对程序、单元测试和技术报告根据留存材料在赛后整理。仓库未收录第二至第四问的原始程序、参赛论文及正式测试日志，无法据此复算正式清除率和平均耗时。
