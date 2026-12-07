"""User Selection Dialog - Styled Version

Frameless, dark-themed dialog for selecting user profiles.
"""

import logging
from PySide6 import QtWidgets, QtCore, QtGui
from user_manager import UserManager
from styled_dialog import StyledDialog, StyledMessageBox, StyledInputDialog
from typing import Optional

# Industry standard: Logger for audit trails
_logger = logging.getLogger(__name__)



class UserSelectionDialog(StyledDialog):
    """Styled dialog for selecting or creating user profiles."""
    
    def __init__(self, user_manager: UserManager, parent=None, *, active_user: Optional[str] = None):
        self.user_manager = user_manager
        self.active_user = user_manager.sanitize_username(active_user) if active_user else None
        self.selected_user: Optional[str] = None
        
        super().__init__(
            parent=parent,
            title="Select Profile",
            header_icon="👤",
            min_width=350,
            max_width=450,
        )

    def _build_content(self, layout: QtWidgets.QVBoxLayout):
        # Instruction
        label = QtWidgets.QLabel("Choose your profile:")
        label.setStyleSheet("font-weight: bold; font-size: 13px; color: #E0E0E0;")
        layout.addWidget(label)

        # User List
        self.user_list = QtWidgets.QListWidget()
        self.user_list.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.SingleSelection)
        self.user_list.setMinimumHeight(150)
        self.refresh_user_list()
        self.user_list.itemDoubleClicked.connect(self.accept_selection)
        layout.addWidget(self.user_list)

        # Management Buttons
        mgmt_layout = QtWidgets.QHBoxLayout()
        
        new_btn = QtWidgets.QPushButton("➕ New Profile")
        new_btn.clicked.connect(self.create_new_user)
        mgmt_layout.addWidget(new_btn)
        
        self.delete_btn = QtWidgets.QPushButton("🗑️ Delete")
        self.delete_btn.setObjectName("dangerButton")
        self.delete_btn.clicked.connect(self.delete_user)
        mgmt_layout.addWidget(self.delete_btn)
        self.user_list.currentItemChanged.connect(self._update_delete_button)
        self._update_delete_button()
        
        layout.addLayout(mgmt_layout)
        
        layout.addSpacing(10)
        
        # Bottom Buttons
        self.add_button_row(layout, [
            ("Exit", "default", self.reject),
            ("Start", "primary", self.accept_selection),
        ])

    def refresh_user_list(self):
        self.user_list.clear()
        users = self.user_manager.get_users()
        for user in users:
            self.user_list.addItem(user)
        
        # Auto-select first user if list is not empty
        if self.user_list.count() > 0:
            self.user_list.setCurrentRow(0)

    def create_new_user(self):
        name, ok = StyledInputDialog.get_text(
            self, 
            "New Profile", 
            "Enter profile name:",
            icon="👤"
        )
        if ok and name:
            name = name.strip()
            if not name:
                return
            
            clean_name = self.user_manager.sanitize_username(name)
            if not clean_name:
                StyledMessageBox.warning(
                    self, 
                    "Invalid Name", 
                    "Name contains invalid characters.",
                    "Allowed: A-Z, 0-9, space, -, _"
                )
                return

            if self.user_manager.create_user(name):
                _logger.info(f"Created new user profile: {name}")  # Industry standard: Audit log
                self.refresh_user_list()
                # Select the new user
                items = self.user_list.findItems(clean_name, QtCore.Qt.MatchFlag.MatchExactly)
                if items:
                    self.user_list.setCurrentItem(items[0])
            else:
                StyledMessageBox.warning(
                    self, 
                    "Error", 
                    "Could not create user.",
                    "Name might be invalid or already taken."
                )

    def _can_delete_selection(self):
        current_item = self.user_list.currentItem()
        return current_item is not None and (
            self.active_user is None
            or self.user_manager.sanitize_username(current_item.text()).casefold() != self.active_user.casefold()
        )

    def _update_delete_button(self):
        can_delete = self._can_delete_selection()
        self.delete_btn.setEnabled(can_delete)
        is_active = self.user_list.currentItem() is not None and not can_delete
        self.delete_btn.setToolTip("Switch profiles before deleting the active profile." if is_active else "")

    def delete_user(self):
        if not self._can_delete_selection():
            return
            
        username = self.user_list.currentItem().text()
        
        result = StyledMessageBox.question(
            self, 
            "Confirm Deletion", 
            f"Are you sure you want to delete profile '{username}'?\n\nThis cannot be undone.",
            ["Cancel", "Delete"]
        )
        
        if result == "Delete":
            if self.user_manager.delete_user(username):
                _logger.info(f"Deleted user profile: {username}")  # Industry standard: Audit log
                self.refresh_user_list()
            else:
                _logger.error(f"Failed to delete user profile: {username}")
                StyledMessageBox.warning(self, "Error", "Could not delete user.")

    def accept_selection(self):
        current_item = self.user_list.currentItem()
        if current_item:
            self.selected_user = current_item.text()
            _logger.info(f"User selected profile: {self.selected_user}")
            self.accept()
        elif self.user_list.count() == 0:
            StyledMessageBox.warning(
                self, 
                "No Profiles", 
                "No user profiles exist yet.\n\nClick '➕ New Profile' to create one."
            )
        else:
            StyledMessageBox.warning(self, "Select User", "Please select a user profile.")
