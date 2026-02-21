import copy
import datetime
import os

from feedgen.feed import FeedGenerator
from markdown_it import MarkdownIt
from staticpipes.checks.html_tags import CheckHtmlTags
from staticpipes.checks.internal_links import CheckInternalLinks
from staticpipes.config import Config
from staticpipes.current_info import CurrentInfo
from staticpipes.jinja2_environment import Jinja2Environment
from staticpipes.pipe_base import BasePipe
from staticpipes.pipes.collection_records_process import PipeCollectionRecordsProcess
from staticpipes.pipes.copy import PipeCopy
from staticpipes.pipes.copy_with_versioning import PipeCopyWithVersioning
from staticpipes.pipes.exclude_underscore_directories import (
    PipeExcludeUnderscoreDirectories,
)
from staticpipes.pipes.jinja2 import PipeJinja2
from staticpipes.processes.jinja2 import ProcessJinja2
from staticpipesdatatig.pipes.load_datatig import PipeLoadDatatig


def render_markdown(content):
    md = MarkdownIt()
    return md.render(content) if content else ""


def date_format(content, format):
    d = datetime.datetime.fromisoformat(content)
    return d.strftime(format)


jinja2_environment = Jinja2Environment(
    filters={"date_format": date_format, "render_markdown": render_markdown}
)


class PipeBuildContext(BasePipe):

    def start_build(self, current_info: CurrentInfo) -> None:

        # blogs posts
        blogs = current_info.get_context("collection").get("blog").get_records()
        blogs = sorted(
            list(blogs),
            key=lambda x: x.get_data().get("published_at").get("value_timestamp"),
            reverse=True,
        )
        current_info.set_context("blogs_sorted", blogs)


class PipeRSSAndAtomFeed(BasePipe):

    def start_build(self, current_info: CurrentInfo) -> None:

        fg = FeedGenerator()
        fg.title("StaticPipes")
        fg.id("https://staticpipes.teacaketech.scot")
        fg.link(href="https://staticpipes.teacaketech.scot")
        fg.generator(generator="StaticPipes")
        fg.description(
            "The unopinionated static website generator in Python that checks the output for you."  # noqa
        )

        for blogs in current_info.get_context("collection").get("blog").get_records():
            fe = fg.add_entry()
            fe.id(
                "https://staticpipes.teacaketech.scot/blogs/{}/".format(blogs.get_id())
            )
            fe.title(blogs.get_data().get("title").get("value"))
            fe.summary(blogs.get_data().get("description").get("value"))
            fe.pubDate(pubDate=blogs.get_data().get("published_at").get("value_iso"))
            fe.updated(updated=blogs.get_data().get("updated_at").get("value_iso"))
            fe.link(
                href="https://staticpipes.teacaketech.scot/blogs/{}/".format(
                    blogs.get_id()
                ),
                rel="alternate",
            )

        fg_rss = copy.deepcopy(fg)
        fg_rss.link(href="https://staticpipes.teacaketech.scot/feed.rss", rel="self")
        self._build_directory.write("/", "feed.rss", fg_rss.rss_str(pretty=True))

        fg_atom = copy.deepcopy(fg)
        fg_atom.link(href="https://staticpipes.teacaketech.scot/feed.atom", rel="self")
        self._build_directory.write("/", "feed.atom", fg_atom.atom_str(pretty=True))


config = Config(
    pipes_and_groups_of_pipes=[
        PipeExcludeUnderscoreDirectories(),
        PipeCopyWithVersioning(extensions=["css"], directories=["css"]),
        PipeCopyWithVersioning(directories=["images"], extensions=["png"]),
        PipeCopy(extensions=["txt", "htaccess"]),
        PipeLoadDatatig(),
        PipeBuildContext(),
        PipeJinja2(jinja2_environment=jinja2_environment),
        PipeCollectionRecordsProcess(
            collection_name="blog",
            processors=[
                ProcessJinja2(
                    template="_templates/blog.html",
                    jinja2_environment=jinja2_environment,
                )
            ],
            output_dir="blogs",
            output_mode="dir",
            context_key_record_id="blog_id",
            context_key_record_data="blog",
        ),
        PipeRSSAndAtomFeed(),
    ],
    checks=[CheckInternalLinks(), CheckHtmlTags()],
    context={},
)

if __name__ == "__main__":
    from staticpipes.cli import cli

    cli(
        config,
        os.path.join(os.path.dirname(os.path.realpath(__file__)), "src"),
        os.path.join(os.path.dirname(os.path.realpath(__file__)), "_site"),
    )
