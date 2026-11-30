import reflex as rx

config = rx.Config(
    app_name="Pet_Finder",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(theme=rx.theme(
            color_mode="light",
            accent_color="violet",
            gray_color="slate",
            radius="large",
            scaling="100%",
        )),
    ]
)