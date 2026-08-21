# XYZ Viewer

XYZ 形式の分子構造をブラウザ上で可視化する、FastAPI + 3Dmol.js 製のウェブサーバーです。
指定したディレクトリ内の `.xyz` ファイルを一覧表示し、単一構造だけでなく複数フレームを含む XYZ ファイルも表示できます。

## 主な機能

- XYZ ファイルおよびサブディレクトリのブラウズ
- Ball & Stick、Stick、Sphere 表示
- マルチフレーム XYZ の再生、停止、フレーム移動
- コメント行から抽出したエネルギーの表示とプロット
- 原子の選択および座標の表示
- 原子間距離、結合角、二面角の計測
- 原子番号ラベルおよび座標軸の表示

## 必要環境

- Python 3.9 以降
- FastAPI
- Uvicorn

## セットアップ

リポジトリを取得し、Python の仮想環境を作成します。

```bash
git clone <repository-url>
cd xyz_viewer
python3 -m venv .venv
source .venv/bin/activate
```

FastAPI と Uvicorn をインストールします。

```bash
python -m pip install --upgrade pip
python -m pip install fastapi "uvicorn[standard]"
```

## XYZ ファイルの配置

表示対象の XYZ ファイルを任意のディレクトリに配置します。既定の参照先は `~/xyz` です。

```text
~/xyz/
├── molecule.xyz
├── trajectory.xyz
└── samples/
    └── water.xyz
```

別のディレクトリを使用する場合は、起動前に環境変数 `XYZ_ROOT` を設定してください。

```bash
export XYZ_ROOT=/path/to/xyz-files
```

`XYZ_ROOT` には、サーバーを実行するユーザーが読み取れるディレクトリを指定してください。

## 起動方法

リポジトリのルートディレクトリで Uvicorn を起動します。

```bash
uvicorn app:app --host 127.0.0.1 --port 50000
```

または、同梱の起動スクリプトを使用できます。

```bash
./run
```

起動後、ブラウザで次の URL を開いてください。

```text
http://127.0.0.1:50000/
```

開発時にコード変更を自動反映する場合は、`--reload` を付けます。

```bash
uvicorn app:app --host 127.0.0.1 --port 50000 --reload
```

LAN 内など別の端末からアクセス可能にする場合は `--host 0.0.0.0` を指定できますが、認証機能は実装されていません。公開範囲、ファイアウォール、リバースプロキシなどを適切に設定してください。

## XYZ ファイル形式

一般的な XYZ 形式を読み込みます。

```text
3
energy=-76.4
O  0.000000  0.000000  0.000000
H  0.758602  0.000000  0.504284
H -0.758602  0.000000  0.504284
```

複数の XYZ ブロックを連続して記述すると、各ブロックをアニメーションのフレームとして扱います。コメント行に `energy=...`、`energy: ...`、または `SCF Done ...` に相当する値がある場合は、エネルギー値として抽出されます。

## API

- `GET /api/health` — サーバーの状態と `XYZ_ROOT` を確認
- `GET /api/list?path=...` — ディレクトリと XYZ ファイルの一覧を取得
- `GET /api/load?file=...` — XYZ ファイルを読み込み、フレーム情報を取得

FastAPI が生成する API ドキュメントは、起動中に次の URL から確認できます。

- Swagger UI: `http://127.0.0.1:50000/docs`
- ReDoc: `http://127.0.0.1:50000/redoc`

## ライセンス

このソフトウェアは [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0.html) の下で公開されています。
