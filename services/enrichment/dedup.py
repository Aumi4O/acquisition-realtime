"""
Deduplication and Entity Resolution
Prevents duplicate leads and merges related records
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple
import hashlib
import re
from dataclasses import dataclass

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.database import LeadDB, PersonDB, CompanyDB
from shared.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class MatchResult:
    """Result of entity matching"""
    matched: bool
    confidence: float
    match_type: str  # exact, fuzzy, probable
    matched_id: Optional[str] = None
    match_reasons: List[str] = None


class EntityResolver:
    """
    Resolves entities to prevent duplicates
    Uses multiple matching strategies
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    # ============== Person Resolution ==============
    
    async def resolve_person(
        self,
        email: Optional[str] = None,
        linkedin_url: Optional[str] = None,
        full_name: Optional[str] = None,
        company_id: Optional[str] = None,
    ) -> MatchResult:
        """
        Find existing person or determine if new
        
        Matching priority:
        1. Email (exact match)
        2. LinkedIn URL (exact match)
        3. Name + Company (fuzzy match)
        """
        # Try email match first
        if email:
            result = await self._match_person_by_email(email)
            if result.matched:
                return result
        
        # Try LinkedIn match
        if linkedin_url:
            result = await self._match_person_by_linkedin(linkedin_url)
            if result.matched:
                return result
        
        # Try name + company match
        if full_name and company_id:
            result = await self._match_person_by_name_company(full_name, company_id)
            if result.matched:
                return result
        
        return MatchResult(
            matched=False,
            confidence=0.0,
            match_type="none",
        )
    
    async def _match_person_by_email(self, email: str) -> MatchResult:
        """Match person by email"""
        email_normalized = email.lower().strip()
        
        query = select(PersonDB).where(PersonDB.email == email_normalized)
        result = await self.session.execute(query)
        person = result.scalar_one_or_none()
        
        if person:
            return MatchResult(
                matched=True,
                confidence=1.0,
                match_type="exact",
                matched_id=str(person.id),
                match_reasons=["email_exact_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    async def _match_person_by_linkedin(self, linkedin_url: str) -> MatchResult:
        """Match person by LinkedIn URL"""
        # Normalize LinkedIn URL
        linkedin_normalized = self._normalize_linkedin_url(linkedin_url)
        
        query = select(PersonDB).where(PersonDB.linkedin_url == linkedin_normalized)
        result = await self.session.execute(query)
        person = result.scalar_one_or_none()
        
        if person:
            return MatchResult(
                matched=True,
                confidence=0.95,
                match_type="exact",
                matched_id=str(person.id),
                match_reasons=["linkedin_exact_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    async def _match_person_by_name_company(
        self,
        full_name: str,
        company_id: str,
    ) -> MatchResult:
        """Match person by name within company"""
        name_normalized = self._normalize_name(full_name)
        
        query = select(PersonDB).where(
            and_(
                PersonDB.company_id == company_id,
                PersonDB.full_name.ilike(f"%{name_normalized}%")
            )
        )
        result = await self.session.execute(query)
        person = result.scalar_one_or_none()
        
        if person:
            # Calculate name similarity
            existing_name = self._normalize_name(person.full_name or "")
            similarity = self._name_similarity(name_normalized, existing_name)
            
            if similarity > 0.8:
                return MatchResult(
                    matched=True,
                    confidence=similarity,
                    match_type="fuzzy",
                    matched_id=str(person.id),
                    match_reasons=["name_company_fuzzy_match"],
                )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    # ============== Company Resolution ==============
    
    async def resolve_company(
        self,
        domain: Optional[str] = None,
        name: Optional[str] = None,
        linkedin_url: Optional[str] = None,
    ) -> MatchResult:
        """
        Find existing company or determine if new
        
        Matching priority:
        1. Domain (exact match)
        2. LinkedIn URL (exact match)
        3. Name (fuzzy match)
        """
        # Try domain match first
        if domain:
            result = await self._match_company_by_domain(domain)
            if result.matched:
                return result
        
        # Try LinkedIn match
        if linkedin_url:
            result = await self._match_company_by_linkedin(linkedin_url)
            if result.matched:
                return result
        
        # Try name match
        if name:
            result = await self._match_company_by_name(name)
            if result.matched:
                return result
        
        return MatchResult(
            matched=False,
            confidence=0.0,
            match_type="none",
        )
    
    async def _match_company_by_domain(self, domain: str) -> MatchResult:
        """Match company by domain"""
        domain_normalized = self._normalize_domain(domain)
        
        query = select(CompanyDB).where(CompanyDB.domain == domain_normalized)
        result = await self.session.execute(query)
        company = result.scalar_one_or_none()
        
        if company:
            return MatchResult(
                matched=True,
                confidence=1.0,
                match_type="exact",
                matched_id=str(company.id),
                match_reasons=["domain_exact_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    async def _match_company_by_linkedin(self, linkedin_url: str) -> MatchResult:
        """Match company by LinkedIn URL"""
        query = select(CompanyDB).where(CompanyDB.linkedin_url == linkedin_url)
        result = await self.session.execute(query)
        company = result.scalar_one_or_none()
        
        if company:
            return MatchResult(
                matched=True,
                confidence=0.95,
                match_type="exact",
                matched_id=str(company.id),
                match_reasons=["linkedin_exact_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    async def _match_company_by_name(self, name: str) -> MatchResult:
        """Match company by name (fuzzy)"""
        name_normalized = self._normalize_company_name(name)
        
        # Search for similar names
        query = select(CompanyDB).where(
            CompanyDB.name.ilike(f"%{name_normalized}%")
        ).limit(5)
        
        result = await self.session.execute(query)
        companies = result.scalars().all()
        
        best_match = None
        best_similarity = 0.0
        
        for company in companies:
            existing_name = self._normalize_company_name(company.name)
            similarity = self._name_similarity(name_normalized, existing_name)
            
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = company
        
        if best_match and best_similarity > 0.85:
            return MatchResult(
                matched=True,
                confidence=best_similarity,
                match_type="fuzzy",
                matched_id=str(best_match.id),
                match_reasons=["name_fuzzy_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    # ============== Lead Resolution ==============
    
    async def resolve_lead(
        self,
        person_id: Optional[str] = None,
        company_id: Optional[str] = None,
        email: Optional[str] = None,
    ) -> MatchResult:
        """Find existing lead"""
        conditions = []
        
        if person_id:
            conditions.append(LeadDB.person_id == person_id)
        if company_id:
            conditions.append(LeadDB.company_id == company_id)
        
        if not conditions and email:
            # Find person by email first
            person_result = await self._match_person_by_email(email)
            if person_result.matched:
                conditions.append(LeadDB.person_id == person_result.matched_id)
        
        if not conditions:
            return MatchResult(matched=False, confidence=0.0, match_type="none")
        
        query = select(LeadDB).where(or_(*conditions))
        result = await self.session.execute(query)
        lead = result.scalar_one_or_none()
        
        if lead:
            return MatchResult(
                matched=True,
                confidence=0.9,
                match_type="exact",
                matched_id=str(lead.id),
                match_reasons=["lead_entity_match"],
            )
        
        return MatchResult(matched=False, confidence=0.0, match_type="none")
    
    # ============== Normalization Helpers ==============
    
    def _normalize_email(self, email: str) -> str:
        """Normalize email address"""
        return email.lower().strip()
    
    def _normalize_domain(self, domain: str) -> str:
        """Normalize domain"""
        domain = domain.lower().strip()
        # Remove www prefix
        if domain.startswith("www."):
            domain = domain[4:]
        # Remove protocol
        domain = re.sub(r'^https?://', '', domain)
        # Remove path
        domain = domain.split("/")[0]
        return domain
    
    def _normalize_linkedin_url(self, url: str) -> str:
        """Normalize LinkedIn URL"""
        url = url.lower().strip()
        # Extract the profile path
        match = re.search(r'linkedin\.com/in/([^/?]+)', url)
        if match:
            return f"https://linkedin.com/in/{match.group(1)}"
        return url
    
    def _normalize_name(self, name: str) -> str:
        """Normalize person name"""
        name = name.lower().strip()
        # Remove titles
        name = re.sub(r'\b(mr|mrs|ms|dr|prof)\.?\s*', '', name)
        # Remove extra whitespace
        name = re.sub(r'\s+', ' ', name)
        return name
    
    def _normalize_company_name(self, name: str) -> str:
        """Normalize company name"""
        name = name.lower().strip()
        # Remove common suffixes
        name = re.sub(r'\b(inc|llc|ltd|corp|co|company|gmbh|ag|sa)\.?\s*$', '', name)
        # Remove "the" prefix
        name = re.sub(r'^the\s+', '', name)
        # Remove extra whitespace
        name = re.sub(r'\s+', ' ', name)
        return name.strip()
    
    def _name_similarity(self, name1: str, name2: str) -> float:
        """Calculate name similarity score"""
        if not name1 or not name2:
            return 0.0
        
        # Exact match
        if name1 == name2:
            return 1.0
        
        # Token-based similarity
        tokens1 = set(name1.split())
        tokens2 = set(name2.split())
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1 & tokens2
        union = tokens1 | tokens2
        
        jaccard = len(intersection) / len(union)
        
        # Boost if all tokens from shorter name are in longer
        if tokens1.issubset(tokens2) or tokens2.issubset(tokens1):
            jaccard = max(jaccard, 0.9)
        
        return jaccard


class DeduplicationEngine:
    """
    Manages deduplication across the system
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self.resolver = EntityResolver(session)
    
    async def process_signal(
        self,
        signal_data: Dict[str, Any],
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """
        Process signal and resolve to existing entities
        
        Returns:
            (lead_id, person_id, company_id) - existing or None if new
        """
        person_id = None
        company_id = None
        lead_id = None
        
        # Extract identifiers from signal
        email = signal_data.get("email")
        domain = signal_data.get("domain") or signal_data.get("company_domain")
        company_name = signal_data.get("company") or signal_data.get("company_name")
        full_name = signal_data.get("full_name") or signal_data.get("name")
        linkedin_url = signal_data.get("linkedin_url")
        
        # Resolve company first
        if domain or company_name or linkedin_url:
            company_result = await self.resolver.resolve_company(
                domain=domain,
                name=company_name,
                linkedin_url=linkedin_url,
            )
            if company_result.matched:
                company_id = company_result.matched_id
                logger.debug(f"Matched existing company: {company_id}")
        
        # Resolve person
        if email or linkedin_url or (full_name and company_id):
            person_result = await self.resolver.resolve_person(
                email=email,
                linkedin_url=linkedin_url,
                full_name=full_name,
                company_id=company_id,
            )
            if person_result.matched:
                person_id = person_result.matched_id
                logger.debug(f"Matched existing person: {person_id}")
        
        # Resolve lead
        if person_id or company_id or email:
            lead_result = await self.resolver.resolve_lead(
                person_id=person_id,
                company_id=company_id,
                email=email,
            )
            if lead_result.matched:
                lead_id = lead_result.matched_id
                logger.debug(f"Matched existing lead: {lead_id}")
        
        return lead_id, person_id, company_id
    
    async def merge_leads(
        self,
        canonical_id: str,
        duplicate_ids: List[str],
    ) -> bool:
        """
        Merge duplicate leads into canonical lead
        
        - Combines signals
        - Updates references
        - Marks duplicates
        """
        # Get canonical lead
        query = select(LeadDB).where(LeadDB.id == canonical_id)
        result = await self.session.execute(query)
        canonical = result.scalar_one_or_none()
        
        if not canonical:
            logger.error(f"Canonical lead not found: {canonical_id}")
            return False
        
        for dup_id in duplicate_ids:
            # Get duplicate lead
            query = select(LeadDB).where(LeadDB.id == dup_id)
            result = await self.session.execute(query)
            duplicate = result.scalar_one_or_none()
            
            if not duplicate:
                continue
            
            # Update canonical with any missing data
            if not canonical.person_id and duplicate.person_id:
                canonical.person_id = duplicate.person_id
            if not canonical.company_id and duplicate.company_id:
                canonical.company_id = duplicate.company_id
            
            # Combine scores (take max)
            canonical.fit_score = max(canonical.fit_score, duplicate.fit_score)
            canonical.intent_score = max(canonical.intent_score, duplicate.intent_score)
            canonical.engagement_score = max(canonical.engagement_score, duplicate.engagement_score)
            
            # Combine signal count
            canonical.signal_count += duplicate.signal_count
            
            # Update latest signal time
            if duplicate.latest_signal_at:
                if not canonical.latest_signal_at or duplicate.latest_signal_at > canonical.latest_signal_at:
                    canonical.latest_signal_at = duplicate.latest_signal_at
            
            # Mark duplicate
            duplicate.canonical_id = canonical_id
            duplicate.status = "merged"
            
            # Track merge
            if not canonical.merged_from:
                canonical.merged_from = []
            canonical.merged_from.append(dup_id)
        
        canonical.updated_at = datetime.utcnow()
        await self.session.commit()
        
        logger.info(f"Merged {len(duplicate_ids)} leads into {canonical_id}")
        return True
    
    def generate_dedup_key(self, data: Dict[str, Any]) -> str:
        """Generate deduplication key from data"""
        # Use email as primary key
        if email := data.get("email"):
            return f"email:{email.lower()}"
        
        # Use LinkedIn as secondary key
        if linkedin := data.get("linkedin_url"):
            match = re.search(r'linkedin\.com/in/([^/?]+)', linkedin.lower())
            if match:
                return f"linkedin:{match.group(1)}"
        
        # Use domain + name as fallback
        domain = data.get("domain", "").lower()
        name = data.get("company", "").lower()
        if domain and name:
            combined = f"{domain}:{name}"
            return f"company:{hashlib.md5(combined.encode()).hexdigest()[:16]}"
        
        # Generate random key for truly new records
        return f"new:{hashlib.md5(str(data).encode()).hexdigest()[:16]}"
