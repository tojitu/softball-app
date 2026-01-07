import streamlit as st
import pandas as pd
from datetime import datetime
import os

# --- ファイル設定 ---
RECORD_FILE = "softball_full_records.csv"
PLAYER_MASTER = "players.csv"

def load_data(file, default_cols):
    if os.path.exists(file):
        try:
            return pd.read_csv(file, encoding='utf-8-sig')
        except:
            return pd.read_csv(file, encoding='cp932')
    return pd.DataFrame(columns=default_cols)

# --- 画面表示設定 ---
st.set_page_config(page_title="ソフトボール記録", layout="wide")
# タイトルを小さく表示
st.markdown("### 🥎 ソフトボール・スコア管理")

players_df = load_data(PLAYER_MASTER, ["チーム名", "選手名", "背番号", "守備位置"])
df_all = load_data(RECORD_FILE, ["日時", "試合名", "チーム", "選手名", "タイプ", "結果", "進塁", "打点_自責", "対戦投手", "得点圏"])

# --- メニュー ---
menu = st.tabs(["📊 入力・編集", "📋 成績一覧", "⚙️ 設定"])

# --- 1. スコア入力・編集タブ ---
with menu[0]:
    if players_df.empty:
        st.error("設定タブから選手を登録してください")
    else:
        # チーム・選手選択をメイン画面に配置
        c_set1, c_set2 = st.columns(2)
        with c_set1:
            all_teams = players_df["チーム名"].unique()
            bat_team = st.selectbox("攻撃チーム", all_teams)
        with c_set2:
            p_teams = [t for t in all_teams if t != bat_team]
            pitch_team = st.selectbox("守備チーム", p_teams if p_teams else all_teams)

        c_set3, c_set4 = st.columns(2)
        with c_set3:
            b_list = players_df[players_df["チーム名"]==bat_team]
            sel_b = st.selectbox("打者", b_list.apply(lambda x: f"{x['背番号']} {x['選手名']}", axis=1))
        with c_set4:
            p_list = players_df[players_df["チーム名"]==pitch_team]
            sel_p = st.selectbox("投手", p_list.apply(lambda x: f"{x['背番号']} {x['選手名']}", axis=1))

        st.divider()
        
        # 入力エリア
        c1, c2, c3 = st.columns([1, 1, 1])
        with c1: is_risp = st.checkbox("得点圏")
        with c2: base = st.selectbox("進塁先", ["アウト", "1塁", "2塁", "3塁", "本塁"], index=1)
        with c3: rbi = st.number_input("打点/自責", 0, 4, 0)

        def save(t, res):
            new = pd.DataFrame({
                "日時": [datetime.now().strftime("%m/%d %H:%M")],
                "試合名": ["試合"], "チーム": [bat_team], "選手名": [sel_b.split(" ")[1]],
                "タイプ": [t], "結果": [res], "進塁": [base], "打点_自責": [rbi],
                "対戦投手": [sel_p.split(" ")[1]], "得点圏": [1 if is_risp else 0]
            })
            updated = pd.concat([df_all, new], ignore_index=True)
            updated.to_csv(RECORD_FILE, index=False, encoding='utf-8-sig')
            st.success(f"記録: {res}")
            st.rerun()

        # 打撃ボタン
        acts = ["単打", "二塁打", "三塁打", "本塁打", "四球", "三振", "ゴロ", "フライ", "犠飛", "死球"]
        cols = st.columns(5)
        for i, a in enumerate(acts):
            with cols[i%5]:
                if st.button(a, use_container_width=True): save("打席", a)
        
        if st.button("🏃 盗塁成功を記録", use_container_width=True): save("走塁", "盗塁成功")

        # 削除セクション
        st.divider()
        st.write("🗑️ 記録の削除")
        if not df_all.empty:
            # インデックスを表示して選択削除
            delete_id = st.number_input("削除するID番号を入力（下の表の左端）", min_value=0, max_value=len(df_all)-1, step=1)
            if st.button("❌ 選択した項目を削除"):
                df_all = df_all.drop(df_all.index[delete_id]).reset_index(drop=True)
                df_all.to_csv(RECORD_FILE, index=False, encoding='utf-8-sig')
                st.warning(f"ID:{delete_id} を削除しました")
                st.rerun()
            
            st.write("▼ 直近の履歴")
            st.dataframe(df_all.tail(5), use_container_width=True)

# --- 2. 成績一覧タブ ---
with menu[1]:
    if not df_all.empty:
        # 打者成績詳細計算
        bat_df = df_all[df_all["タイプ"]=="打席"]
        def calc_stats(g):
            hits = g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打"]).sum()
            ab = g["結果"].isin(["単打", "二塁打", "三塁打", "本塁打", "三振", "ゴロ", "フライ"]).sum()
            tb = (g["結果"]=="単打").sum() + (g["結果"]=="二塁打").sum()*2 + (g["結果"]=="三塁打").sum()*3 + (g["結果"]=="本塁打").sum()*4
            avg = hits/ab if ab>0 else 0
            slg = tb/ab if ab>0 else 0
            return pd.Series({"打数": ab, "安打": hits, "打点": g["打点_自責"].sum(), "打率": f"{avg:.3f}", "長打率": f"{slg:.3f}"})
        
        st.write("### 🏏 打者成績")
        st.dataframe(bat_df.groupby(["チーム", "選手名"]).apply(calc_stats), use_container_width=True)
        
        st.write("### ⚾ 投手成績")
        p_stats = bat_df.groupby("対戦投手").agg({"結果": [lambda x: x.isin(["単打", "二塁打", "三塁打", "本塁打"]).sum(), lambda x: (x=="三振").sum()], "打点_自責": "sum"})
        p_stats.columns = ["被安打", "奪三振", "自責点"]
        st.dataframe(p_stats, use_container_width=True)
        
        st.write("### 📜 全履歴（削除用ID確認）")
        st.dataframe(df_all, use_container_width=True)

# --- 3. 設定タブ ---
with menu[2]:
    st.write("🆕 選手登録")
    with st.form("p_reg"):
        t, n, no, pos = st.text_input("チーム名"), st.text_input("選手名"), st.text_input("背番号"), st.text_input("位置")
        if st.form_submit_button("登録"):
            new_p = pd.DataFrame([[t, n, no, pos]], columns=players_df.columns)
            pd.concat([players_df, new_p], ignore_index=True).to_csv(PLAYER_MASTER, index=False, encoding='utf-8-sig')
            st.success("登録完了"); st.rerun()
