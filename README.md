# Robotics Lab · Python 移动机器人路径规划与视觉识别

**[在线体验 · 绘制地图并对比 A*、Dijkstra 和 RRT](https://burningmoon111.github.io/robotics-lab/)**

[English](README.en.md) · [运行指南](#本地运行) · [数据与引用](SOURCES.md) · [实验结果](results/)

用 Python 对比 A*、Dijkstra 和 RRT 如何绕过同一组障碍，再探索沿墙导航中的测距故障和 GTSRB 交通标志识别。

[播放搜索动画](assets/planners.gif) · [查看导航仿真](assets/navigation.gif) · [查看限速牌误判](assets/errors.png)

![三种路径规划算法对比](assets/planners-preview.png)

图中 A* 和 Dijkstra 找到相同长度的路线，A* 少扩展了 331 个网格。RRT 展示随机种子 0 找到的第一条路线，采样次数和网格扩展数的含义不同。

**在同一张地图上，给机器人更多朝向终点的机会，能更快找到路径吗？** 在交错挡板场景中，RRT 每次以 10% 的概率直接采样终点，400 次尝试内有 23/30 次成功。把概率改为 60%，同样的预算下变成 0/30。把预算增加到 1,200 次后，这一组又有 30/30 次成功。

![同一张交错挡板地图上三种目标采样概率的搜索过程](assets/goal-bias.gif)

每个面板播放随机种子 0 的探索过程，黄色代表找到的路线。面板独立归一化播放进度，动画速度不能用来比较耗时。

| 实验 | 可以修改的条件 | 代码 | 在线演示 |
|---|---|---|---|
| 路径搜索与缩短 | 地图、随机种子、目标采样概率、预算 | [规划器](lab/planners.py) · [路线对比](lab/route.py) | [Kaggle](https://www.kaggle.com/code/burnmoon/path-planning-a-star-dijkstra-and-rrt) |
| 沿墙控制与传感器故障 | 立柱位置、测距状态、初始距离 | [控制与仿真](lab/wall.py) | [Kaggle](https://www.kaggle.com/code/burnmoon/robot-wall-following-24-readings-or-two-distances) |
| 限速标志分类 | 分辨率、亮度、模糊程度 | [视觉实验](lab/signs.py) | [Kaggle](https://www.kaggle.com/code/burnmoon/gtsrb-when-50-looks-like-30) |

## 本地运行

在仓库根目录用 Python 3.13 创建环境。以下命令适用于 Windows PowerShell，macOS 和 Linux 请将激活命令替换为 `source .venv/bin/activate`。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py route
python -m unittest discover -s tests -v
```

打开 `outputs/route/route-lab.png` 查看第一次演示。前三个命令完成环境安装后，路径规划和沿墙实验都可以离线运行。再次运行同一实验会更新对应输出，仓库中的 results 保留参考结果。

## 01 · 跳过哪些转折点？

![RRT 初始路径、缩短后路线、A 星网格参考](assets/route-lab.png)

从 RRT 的第一条可行路线出发，按顺序保留部分路径点。若两点之间没有障碍，就允许跳过中间点。把可直达的点对组成有向无环图，再用动态规划求最短的有序子序列。交错挡板上 30 个随机种子的路径长度降幅中位数为 **21.44%**。[逐条记录](results/shortcuts.csv)

```bash
python run.py route --map Slalom --seed 0 --bias 0.6 --budget 400
python run.py route --map Slalom --seed 0 --bias 0.6 --budget 1200
python run.py planning
```

可选地图有 Aisle、Slalom 和 Trap。A* 与 Dijkstra 使用八邻域，RRT 将端点取整到格心，方向选择更多。三者均禁止擦角。模型将机器人看作质点，尚未约束车体、转弯半径或速度。[三种算法动画](assets/planners.gif)

## 02 · 一根立柱暴露的故障

![正常和左侧测距失效的机器人并行仿真](assets/navigation.gif)

深度为 3 的决策树用前方、左侧两个距离汇总量预测历史转向指令。来自同一房间的顺序验证得到平均宏 F1 约 0.9975。把模型接入仿真后，左侧距离固定返回 5 米时，空房间 5 次均未碰撞，有立柱时 5 次均发生接触。[30 次仿真数据](results/trials.csv)

```bash
python run.py wall
python run.py wall --pillar 2.6
```

第一个命令使用默认立柱横坐标 3.4 米。动画由简化的运动学模型生成。数据中的两个方向特征来自多路传感器，真实硬件能否稳定运行仍需单独验证。

## 03 · 什么时候会把 50 看成 30？

![六种图像条件下的宏 F1 对比](assets/stress.png)

先从 [Kaggle GTSRB](https://www.kaggle.com/datasets/meowmeowmeowmeowmeow/gtsrb-german-traffic-sign) 下载原始 ZIP，保留压缩格式。把下方参数改为实际文件位置。

```bash
python run.py signs --data "../TrafficSigns/gtsrb-german-traffic-sign.zip"
```

使用 12,780 张训练图和 4,170 张测试图，按标注框裁出八类限速牌。加入低分辨率训练副本后，本地 12 像素输入的宏 F1 从 0.519 提升到 0.843，清晰图从 0.922 降到 0.887。增加样本也改变了总训练权重。不同平台的浮点运算可能带来细微差异。[本地分数](results/scores.csv) · [错误案例](assets/errors.png)

代码、可视化和实验说明使用 OpenAI Codex 辅助制作。所有结果来自公开数据或合成地图。
