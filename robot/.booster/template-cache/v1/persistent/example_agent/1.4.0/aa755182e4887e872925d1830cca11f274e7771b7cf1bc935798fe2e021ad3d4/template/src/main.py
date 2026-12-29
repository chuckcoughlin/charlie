# coding: utf-8
"""Example Agent - Python version demonstrating booster_agent_framework usage."""

from typing import cast

from booster_agent_framework import (
    AgentBase,
    AgentFeatures,
    Component,
    ComponentStatePageProxy,
    DefaultStateIconComponent,
    LocaleString,
)
from boosteros.robots.booster import BoosterRobot

WALK_PAGE_ID: str = "walk_page"

COMPONENT_WAVE_ACTION: str = "wave_action"
COMPONENT_CUSTOM_ACTION: str = "custom_action"
ROBOT_WAVE_ACTION_ID: str = "hand_wave"


class ExampleAgent(AgentBase):
    """Example agent demonstrating component setup."""

    def __init__(self):
        super().__init__(AgentFeatures(enable_auto_getup=True))
        self.robot = BoosterRobot()
        self.setup_components()

    def on_agent_activated(self):
        """Called when the Agent is activated."""

        self.logger.info("ExampleAgent is activated")

    def on_agent_close(self):
        """Called when the Agent is closing."""

        self.logger.info("ExampleAgent is closing")

    def setup_components(self):
        """Set up the Agent's button components."""

        self.page_proxy = ComponentStatePageProxy(self)
        walk_page_id = WALK_PAGE_ID
        self.page_proxy.register_page(
            walk_page_id, lambda *_: self.robot.get_mode() == "walk"
        )

        # ---------------------------------------------------------------------
        # Example: one ready-to-run action button.
        # ---------------------------------------------------------------------
        wave_action_component = DefaultStateIconComponent(
            COMPONENT_WAVE_ACTION,
            LocaleString({"en": "Wave", "zh": "挥手"}),
            "res/wave.png",
            False,
            self.on_wave_action_component_click,
        )
        self.page_proxy.register_component(walk_page_id, wave_action_component)

        # ---------------------------------------------------------------------
        # Customization section
        # ---------------------------------------------------------------------
        # Instantiate the custom button component. Replace the component ID,
        # label, icon path, and callback with your own feature.
        custom_component = DefaultStateIconComponent(
            COMPONENT_CUSTOM_ACTION,
            LocaleString({"en": "Custom Action", "zh": "自定义动作"}),
            "",
            False,
            self.on_custom_component_click,
        )

        # Register the custom button component on the walk page.
        self.page_proxy.register_component(walk_page_id, custom_component)

    def on_custom_component_click(self, component: Component) -> LocaleString | None:
        """Custom button callback."""

        # self.robot is the BoosterRobot instance and can be used directly here.
        # Example: uncomment the following lines to run the wave action on click.
        # self.robot.do_action(ROBOT_WAVE_ACTION_ID)
        # return LocaleString(
        #     {"en": "Wave action started.", "zh": "已开始挥手动作"}
        # )

        self.logger.info(f"Custom component clicked: {component.id}")
        return LocaleString(
            {
                "en": "Custom button clicked. Add your robot logic here.",
                "zh": "已点击自定义按钮，可在此处添加机器人逻辑",
            }
        )

    def on_wave_action_component_click(
        self, component: Component
    ) -> LocaleString | None:
        """Handle wave component click events by starting or stopping the wave action."""

        # Read the icon state to decide whether to start or stop the action.
        state_icon = cast(DefaultStateIconComponent, component)

        self.logger.info(
            f"Wave component clicked: {component.id}, "
            + f"action: {ROBOT_WAVE_ACTION_ID}, state: {state_icon.state}"
        )

        if not state_icon.state:
            try:
                # Start the action when the component is currently inactive.
                def on_action_done(_):
                    # Sync the component state when the action finishes automatically.
                    self.logger.info(
                        "Action finished; updating component state to false"
                    )
                    state_icon.state = False
                    self.component_manager.update_component(state_icon)

                _ = self.robot.do_action(
                    ROBOT_WAVE_ACTION_ID,
                    on_done=on_action_done,
                )

                # Keep the component state in sync with the action state shown in the UI.
                state_icon.state = True
                self.component_manager.update_component(state_icon)
            except Exception as e:
                self.logger.warn(
                    f"Action start skipped: component_id={component.id}, "
                    + f"action_id={ROBOT_WAVE_ACTION_ID}, "
                    + f"error={e.__class__.__name__}: {e}"
                )
                return LocaleString(
                    {
                        "en": "Action running, please wait.",
                        "zh": "动作进行中，请稍后再试",
                    }
                )
        else:
            # Cancel the active action task when the component is already active.
            active_tasks = self.robot.get_active_tasks(
                filter=lambda task: (
                    task.type == "action" and task.task_id == ROBOT_WAVE_ACTION_ID
                )
            )

            if not active_tasks:
                self.logger.warn(
                    f"No active action task to cancel: component_id={component.id}, "
                    + f"action_id={ROBOT_WAVE_ACTION_ID}"
                )
                return None

            # Check if the action is interruptible.
            action_info = next(
                (
                    action_info
                    for action_info in self.robot.list_actions()
                    if action_info.id == active_tasks[0].task_id
                ),
                None,
            )
            if action_info and not action_info.interruptible:
                return LocaleString(
                    {
                        "en": "Action not interruptible, please wait.",
                        "zh": "动作不可中断，请等待动作完成",
                    }
                )

            # stop the running action
            active_tasks[0].cancel()

        return None
