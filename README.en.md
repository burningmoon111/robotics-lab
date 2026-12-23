# Robotics Lab · Python Path Planning and Robot Vision

**[Live demo · Draw a map and compare A*, Dijkstra and RRT](https://burningmoon111.github.io/robotics-lab/)**

[中文](README.md) · [Data and attribution](SOURCES.md)

Compare A*, Dijkstra and RRT on the same map. Explore wall following under sensor failure and GTSRB traffic sign recognition under blur and low resolution.

[Watch the search](assets/planners.gif) · [Replay a sensor fault](assets/navigation.gif) · [Inspect sign errors](assets/errors.png)

![Python path planning with Dijkstra, A* and RRT](assets/planners-preview.png)

A* expanded 331 fewer cells than Dijkstra at the same path cost. The RRT panel shows the first solution for seed 0. Sample counts and grid expansions measure different operations.

How do obstacles, faulty measurements and low resolution affect robot decisions? The experiments below run on CPU with Python 3.13. All commands start at the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py route --map Slalom --bias 0.1 --budget 1200 --seed 0
python -m unittest discover -s tests -v
```

On Windows activate with ` .venv/Scripts/Activate.ps1 `. Output files go to `outputs/<experiment>/` and are replaced on reruns. Reference CSVs stay in [results](results/).

### Search and shortcutting

Run `python run.py planning` for all three maps. In Slalom, a goal bias of 60% produced zero solutions in 30 trials at 400 attempts. With 1,200 attempts it solved all 30. The animation normalizes progress per panel. Grid search and grid-snapped RRT allow different headings. We model a point and reject corner contact.

![Routes before and after shortcutting](assets/route-lab.png)

A dynamic program keeps the shortest collision-free ordered subsequence of the initial RRT waypoints. At 10% bias and 1,200 attempts, the median reduction across 30 Slalom paths was 21.44%. Turning constraints are outside this model.

### Sensor faults

Run `python run.py wall --pillar 3.4` to train on the bundled UCI readings and run 30 simulations. A tree trained on summaries of the front and left sectors imitated commands on a repeated route. With the left range stuck at 5 m, five starts survived an empty room, but all five led to contact after adding a pillar. [Simulation replay](assets/navigation.gif)

### Speed limits

Download the [original GTSRB archive](https://www.kaggle.com/datasets/meowmeowmeowmeowmeow/gtsrb-german-traffic-sign) and run `python run.py signs --data /path/to/gtsrb-german-traffic-sign.zip`. The model uses annotated crops from eight classes. Adding 12 px training copies raised macro F1 from .519 to .843 at 12 px, while clean-crop scores fell from .922 to .887. Samples and total training weight both increased. [Error examples](assets/errors.png)

Developed with OpenAI Codex assistance. These are experiments on synthetic maps and recorded data. Performance on physical hardware remains untested.
