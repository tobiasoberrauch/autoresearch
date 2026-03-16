from sqlalchemy import select, func, or_

from src.models.base import async_session
from src.models.data_source import DataSource
from src.models.data_file import DataFile


class CatalogService:
    """Manage persistent catalog of discovered data sources."""

    async def list_sources(self, domain: str | None = None,
                           status: str | None = None) -> list[dict]:
        """
        List cataloged data sources with optional filters.

        Returns list of dicts with: id, name, url, platform, domain,
        relevance_score, status, discovered_at, file_count
        """
        async with async_session() as session:
            query = select(DataSource)
            if domain:
                query = query.where(DataSource.domain == domain)
            if status:
                query = query.where(DataSource.status == status)
            query = query.order_by(DataSource.relevance_score.desc().nullslast())
            result = await session.execute(query)
            sources = result.scalars().all()

            # For each source, count files
            output = []
            for src in sources:
                file_count_q = select(func.count()).where(DataFile.data_source_id == src.id)
                file_count = (await session.execute(file_count_q)).scalar() or 0
                output.append({
                    "id": str(src.id),
                    "name": src.name,
                    "url": src.url,
                    "platform": src.platform,
                    "domain": src.domain or "",
                    "relevance_score": src.relevance_score,
                    "status": src.status,
                    "discovered_at": src.discovered_at.isoformat() if src.discovered_at else "",
                    "file_count": file_count,
                })
            return output

    async def search_sources(self, keywords: str) -> list[dict]:
        """Search catalog by keyword (matches name, description, domain)."""
        async with async_session() as session:
            pattern = f"%{keywords}%"
            query = select(DataSource).where(
                or_(
                    DataSource.name.ilike(pattern),
                    DataSource.description.ilike(pattern),
                    DataSource.domain.ilike(pattern),
                )
            ).order_by(DataSource.relevance_score.desc().nullslast())
            result = await session.execute(query)
            sources = result.scalars().all()
            return [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "url": s.url,
                    "platform": s.platform,
                    "domain": s.domain or "",
                    "relevance_score": s.relevance_score,
                    "status": s.status,
                }
                for s in sources
            ]

    async def get_status_summary(self) -> dict:
        """Return counts by status."""
        async with async_session() as session:
            query = select(
                DataSource.status, func.count()
            ).group_by(DataSource.status)
            result = await session.execute(query)
            counts = {row[0]: row[1] for row in result.all()}
            total = sum(counts.values())
            return {
                "total": total,
                "discovered": counts.get("discovered", 0),
                "downloaded": counts.get("downloaded", 0),
                "imported": counts.get("imported", 0),
                "unavailable": counts.get("unavailable", 0),
            }

    async def update_status(self, source_url: str, status: str) -> bool:
        """Update a data source's status. Returns True if found and updated."""
        async with async_session() as session:
            query = select(DataSource).where(DataSource.url == source_url)
            result = await session.execute(query)
            source = result.scalar_one_or_none()
            if not source:
                return False
            source.status = status
            await session.commit()
            return True
