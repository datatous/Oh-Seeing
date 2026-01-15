"""
Task 타이머 앱
공부할 때 사용하는 간단한 Task 타이머 애플리케이션
"""
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import winsound  # Windows용 알람 소리
import platform


class TaskTimerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Task 타이머 - 공부용")
        self.root.geometry("600x700")
        self.root.resizable(True, True)
        
        # Task 리스트 저장
        self.tasks = []
        self.current_task_index = -1
        self.is_running = False
        self.remaining_seconds = 0
        self.timer_thread = None
        
        # UI 구성
        self.setup_ui()
        
    def setup_ui(self):
        """UI 구성 요소 생성"""
        # 상단: Task 추가 섹션
        add_frame = ttk.LabelFrame(self.root, text="새 Task 추가", padding=10)
        add_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Task 이름 입력
        ttk.Label(add_frame, text="Task 이름:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.task_name_entry = ttk.Entry(add_frame, width=30)
        self.task_name_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # 시간 입력 (분)
        ttk.Label(add_frame, text="시간 (분):").grid(row=0, column=2, sticky=tk.W, padx=5, pady=5)
        self.time_entry = ttk.Entry(add_frame, width=10)
        self.time_entry.grid(row=0, column=3, padx=5, pady=5)
        
        # 추가 버튼
        add_btn = ttk.Button(add_frame, text="추가", command=self.add_task)
        add_btn.grid(row=0, column=4, padx=5, pady=5)
        
        # Task 리스트 섹션
        list_frame = ttk.LabelFrame(self.root, text="Task 리스트", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Treeview로 Task 리스트 표시
        columns = ("task", "time", "status")
        self.task_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        self.task_tree.heading("task", text="Task 이름")
        self.task_tree.heading("time", text="시간 (분)")
        self.task_tree.heading("status", text="상태")
        self.task_tree.column("task", width=300)
        self.task_tree.column("time", width=100)
        self.task_tree.column("status", width=150)
        self.task_tree.pack(fill=tk.BOTH, expand=True)
        
        # 삭제 버튼
        delete_btn = ttk.Button(list_frame, text="선택한 Task 삭제", command=self.delete_task)
        delete_btn.pack(pady=5)
        
        # 현재 진행 중인 Task 표시
        current_frame = ttk.LabelFrame(self.root, text="현재 진행 중", padding=10)
        current_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.current_task_label = ttk.Label(current_frame, text="진행 중인 Task 없음", font=("Arial", 12, "bold"))
        self.current_task_label.pack(pady=5)
        
        self.timer_label = ttk.Label(current_frame, text="00:00", font=("Arial", 24, "bold"), foreground="blue")
        self.timer_label.pack(pady=5)
        
        # 컨트롤 버튼
        control_frame = ttk.Frame(self.root)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.start_btn = ttk.Button(control_frame, text="시작", command=self.start_timer, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.pause_btn = ttk.Button(control_frame, text="일시정지", command=self.pause_timer, width=15, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="중지", command=self.stop_timer, width=15, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        self.complete_btn = ttk.Button(control_frame, text="완료하고 다음", command=self.complete_current_task, width=15, state=tk.DISABLED)
        self.complete_btn.pack(side=tk.LEFT, padx=5)
        
    def add_task(self):
        """새 Task 추가"""
        task_name = self.task_name_entry.get().strip()
        time_str = self.time_entry.get().strip()
        
        if not task_name:
            messagebox.showwarning("경고", "Task 이름을 입력해주세요.")
            return
        
        try:
            time_minutes = int(time_str)
            if time_minutes <= 0:
                raise ValueError("시간은 0보다 큰 값이어야 합니다.")
        except ValueError:
            messagebox.showerror("오류", "올바른 시간(분)을 입력해주세요.")
            return
        
        # Task 추가
        task = {
            "name": task_name,
            "time_minutes": time_minutes,
            "status": "대기"
        }
        self.tasks.append(task)
        
        # Treeview에 추가
        self.task_tree.insert("", tk.END, values=(task_name, f"{time_minutes}분", "대기"))
        
        # 입력 필드 초기화
        self.task_name_entry.delete(0, tk.END)
        self.time_entry.delete(0, tk.END)
        
    def delete_task(self):
        """선택한 Task 삭제"""
        selected = self.task_tree.selection()
        if not selected:
            messagebox.showwarning("경고", "삭제할 Task를 선택해주세요.")
            return
        
        # 선택한 항목의 인덱스 찾기
        item = selected[0]
        index = self.task_tree.index(item)
        
        # Task 리스트에서 삭제
        self.tasks.pop(index)
        
        # Treeview에서 삭제
        self.task_tree.delete(item)
        
        # 현재 진행 중인 task 인덱스 조정
        if self.current_task_index > index:
            self.current_task_index -= 1
        elif self.current_task_index == index:
            # 현재 진행 중인 task를 삭제한 경우
            self.stop_timer()
            
    def start_timer(self):
        """타이머 시작"""
        if not self.tasks:
            messagebox.showwarning("경고", "Task를 먼저 추가해주세요.")
            return
        
        if self.is_running:
            return
        
        # 첫 번째 task부터 시작
        if self.current_task_index < 0:
            self.current_task_index = 0
        
        if self.current_task_index >= len(self.tasks):
            messagebox.showinfo("완료", "모든 Task를 완료했습니다!")
            return
        
        # 현재 task 정보 가져오기
        current_task = self.tasks[self.current_task_index]
        
        # 남은 시간 설정 (일시정지 상태가 아니면 처음부터)
        if self.remaining_seconds <= 0:
            self.remaining_seconds = current_task["time_minutes"] * 60
        
        # 상태 업데이트
        self.is_running = True
        current_task["status"] = "진행 중"
        
        # UI 업데이트
        self.update_task_list()
        self.current_task_label.config(text=f"진행 중: {current_task['name']}")
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.NORMAL)
        self.complete_btn.config(state=tk.NORMAL)
        
        # 타이머 스레드 시작
        self.timer_thread = threading.Thread(target=self.timer_loop, daemon=True)
        self.timer_thread.start()
        
    def pause_timer(self):
        """타이머 일시정지"""
        self.is_running = False
        self.pause_btn.config(state=tk.DISABLED)
        self.start_btn.config(state=tk.NORMAL)
        
    def stop_timer(self):
        """타이머 중지"""
        self.is_running = False
        self.remaining_seconds = 0
        
        # 현재 task 상태 업데이트
        if 0 <= self.current_task_index < len(self.tasks):
            self.tasks[self.current_task_index]["status"] = "대기"
        
        # UI 업데이트
        self.update_task_list()
        self.current_task_label.config(text="진행 중인 Task 없음")
        self.timer_label.config(text="00:00")
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)
        self.complete_btn.config(state=tk.DISABLED)
        
    def complete_current_task(self):
        """현재 Task 완료하고 다음으로"""
        if self.current_task_index < 0 or self.current_task_index >= len(self.tasks):
            return
        
        # 현재 task 완료 처리
        current_task = self.tasks[self.current_task_index]
        current_task["status"] = "완료"
        
        # 타이머 중지
        self.is_running = False
        self.remaining_seconds = 0
        
        # 다음 task로 이동
        self.current_task_index += 1
        
        # UI 업데이트
        self.update_task_list()
        
        if self.current_task_index >= len(self.tasks):
            # 모든 task 완료
            self.current_task_label.config(text="모든 Task 완료!")
            self.timer_label.config(text="00:00")
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
            self.complete_btn.config(state=tk.DISABLED)
            messagebox.showinfo("완료", "모든 Task를 완료했습니다! 🎉")
        else:
            # 다음 task 준비
            self.current_task_label.config(text="다음 Task 준비됨")
            self.timer_label.config(text="00:00")
            self.start_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
            self.complete_btn.config(state=tk.DISABLED)
            
    def timer_loop(self):
        """타이머 루프 (별도 스레드에서 실행)"""
        while self.is_running and self.remaining_seconds > 0:
            # 시간 표시 업데이트
            minutes = self.remaining_seconds // 60
            seconds = self.remaining_seconds % 60
            time_str = f"{minutes:02d}:{seconds:02d}"
            
            # UI 업데이트 (메인 스레드에서 실행)
            self.root.after(0, lambda: self.timer_label.config(text=time_str))
            
            # 1초 대기
            time.sleep(1)
            self.remaining_seconds -= 1
        
        # 시간이 다 되었을 때
        if self.remaining_seconds <= 0 and self.is_running:
            self.root.after(0, self.time_up)
    
    def time_up(self):
        """시간 종료 알람"""
        if self.current_task_index < 0 or self.current_task_index >= len(self.tasks):
            return
        
        current_task = self.tasks[self.current_task_index]
        
        # 알람 소리 재생 (Windows)
        if platform.system() == "Windows":
            try:
                winsound.Beep(1000, 500)  # 1000Hz, 0.5초
                winsound.Beep(1000, 500)
            except:
                pass
        
        # 알람 팝업
        messagebox.showinfo(
            "시간 종료! ⏰",
            f"'{current_task['name']}' Task 시간이 종료되었습니다!\n\n완료하고 다음 Task로 넘어가시겠습니까?",
            icon=messagebox.INFO
        )
        
        # 타이머 중지
        self.is_running = False
        
    def update_task_list(self):
        """Task 리스트 UI 업데이트"""
        # 모든 항목 삭제 후 다시 추가
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        
        # Task 리스트 다시 표시
        for i, task in enumerate(self.tasks):
            status = task["status"]
            if i == self.current_task_index and self.is_running:
                status = "진행 중"
            self.task_tree.insert("", tk.END, values=(
                task["name"],
                f"{task['time_minutes']}분",
                status
            ))


def main():
    """메인 함수"""
    root = tk.Tk()
    app = TaskTimerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
