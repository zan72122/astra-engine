# C01 水 × 表面張力/屈折「葉の上の水滴」
担当: Codex Cloud セッション（B第2波・最優先）
題材: 葉脈のある葉の上で、水滴が丸く留まり、合体して大きくなり、重みで転がる。参考: refs/ref_leaf_droplets.jpeg
最初の作業: CHALLENGES.md の指示どおり、既存の Drop::merge / Drop::roll による2滴の試験を再現し、葉脈上の描画につなぐ。合体は球近似で検証済み。葉の濡れ色・屈折・液橋は未着手で、ここが今回の主戦場。
計測指標: 合体前後の体積誤差、接触から合体までの時間、葉脈の屈折ずれ、濡れ色の持続時間。
進め方: PDCA最低3周。各周で KNOWHOW.md へ追記（before/after比較画像＋確認方法つき）。PROGRESS.md に heartbeat と完了マーカー STATUS: COMPLETED。
完了条件: 完了前に担当ブランチ codex/c01 へ push し、PR を作るまでが仕事（push されていない完了は未完了）。
