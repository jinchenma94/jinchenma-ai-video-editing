# 动作音效

公开库内的 WAV 均由[合成脚本](../scripts/synthesize_sfx.py)从波形与噪声生成，无私人录音、第三方采样或配乐。名称代表动作。使用者可以把选中的事件直接写入分镜，安装即可渲染。

| 动作 | 可选音效 |
| --- | --- |
| 点按钮、选中、单键、连续输入 | click、key-press、typing |
| 气泡、物体弹出、飞入或长扫过 | bubble、pop、whoosh-short、sweep |
| 正向确认、出结果、消息、强调、灵感 | confirm、chime、notification、ping、idea |
| 错误、盖章、轻敲、重击、数字失真 | error、stamp、tap、impact、glitch |
| 轻提醒、包袱、窘迫、离场 | water-drop、comic-croak、comic-pause、sting、quick-exit、double-exit |
| 脚步、像素升级、金币、支付 | step、level-up、coin、coin-roll、payment |

在实际点按钮、打字、物体飞过、结果揭晓时选声。普通切镜、人物缩放和清单逐行出现默认静音。相邻动作通常只保留一次；重击和笑点压低音量，盖章落点对齐印章接触纸面的时刻。公开版的文件从起音开始；at 填入场景内希望听到它的秒数。例：`"sfx":[{"name":"click","at":1.16,"volume":0.35}]`。样片里同时听原声和音效，必要时调低或删除。文件夹只收录可公开分发的合成版本。
