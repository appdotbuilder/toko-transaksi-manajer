from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime, date
from typing import Optional, List
from decimal import Decimal
from enum import Enum


class DocumentType(str, Enum):
    NOTA_PEMBELIAN = "nota_pembelian"
    KWITANSI = "kwitansi"
    INVOICE = "invoice"
    BAST = "bast"
    SURAT_PESANAN = "surat_pesanan"
    PROFORMA_INVOICE = "proforma_invoice"


class JenisJasa(str, Enum):
    KONSULTASI = "konsultasi"
    PELATIHAN = "pelatihan"
    INSTALASI = "instalasi"
    MAINTENANCE = "maintenance"
    LAINNYA = "lainnya"


# Persistent models (stored in database)
class StorProfile(SQLModel, table=True):
    __tablename__ = "store_profiles"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    nama_toko: str = Field(max_length=200)
    alamat: str = Field(max_length=500)
    telepon: str = Field(max_length=50)
    email: str = Field(max_length=255, regex=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    npwp: str = Field(max_length=30)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    transactions: List["Transaction"] = Relationship(back_populates="store_profile")


class Transaction(SQLModel, table=True):
    __tablename__ = "transactions"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    transaction_id: str = Field(unique=True, max_length=50)
    tanggal: date = Field(default_factory=date.today)
    nama_sekolah: str = Field(max_length=300)
    alamat_sekolah: str = Field(max_length=500)
    nama_bendahara: str = Field(max_length=200)
    kurir: str = Field(max_length=200)
    catatan_tambahan: str = Field(default="", max_length=1000)

    # Tax settings
    ppn_enabled: bool = Field(default=False)
    pph22_enabled: bool = Field(default=False)
    pph23_enabled: bool = Field(default=False)

    # Tax rates (as percentages)
    ppn_rate: Decimal = Field(default=Decimal("11.0"), max_digits=5, decimal_places=2)
    pph22_rate: Decimal = Field(default=Decimal("1.5"), max_digits=5, decimal_places=2)
    pph23_rate: Decimal = Field(default=Decimal("2.0"), max_digits=5, decimal_places=2)

    # PPh 23 specific fields
    nilai_jasa: Optional[Decimal] = Field(default=None, max_digits=15, decimal_places=2)
    jenis_jasa: Optional[JenisJasa] = Field(default=None)

    # School NPWP (required when any tax is enabled)
    npwp_sekolah: Optional[str] = Field(default=None, max_length=30)

    # Calculated totals
    subtotal: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_ppn: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_pph22: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_pph23: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)
    total_transaction: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)

    # Materai requirement (auto-calculated based on total >= 5,000,000)
    requires_materai: bool = Field(default=False)

    store_profile_id: int = Field(foreign_key="store_profiles.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    store_profile: StorProfile = Relationship(back_populates="transactions")
    transaction_items: List["TransactionItem"] = Relationship(back_populates="transaction", cascade_delete=True)


class TransactionItem(SQLModel, table=True):
    __tablename__ = "transaction_items"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    kode_barang: str = Field(max_length=100)
    nama_barang: str = Field(max_length=300)
    kuantitas: int = Field(gt=0)
    harga_satuan: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    diskon: Decimal = Field(default=Decimal("0"), max_digits=5, decimal_places=2)  # Percentage
    subtotal_item: Decimal = Field(default=Decimal("0"), max_digits=15, decimal_places=2)

    transaction_id: int = Field(foreign_key="transactions.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    transaction: Transaction = Relationship(back_populates="transaction_items")


class DocumentSettings(SQLModel, table=True):
    __tablename__ = "document_settings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    transaction_id: int = Field(foreign_key="transactions.id", unique=True)

    # Optional document overrides
    tanggal_dokumen_override: Optional[date] = Field(default=None)
    kota_kabupaten: Optional[str] = Field(default=None, max_length=200)
    nama_kurir_ttd: Optional[str] = Field(default=None, max_length=200)  # For BAST signature
    nama_penerima_ttd: Optional[str] = Field(default=None, max_length=200)  # For BAST signature

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    transaction: Transaction = Relationship()


class GeneratedDocument(SQLModel, table=True):
    __tablename__ = "generated_documents"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    transaction_id: int = Field(foreign_key="transactions.id")
    document_type: DocumentType
    document_html: str = Field(sa_column=Column(JSON))  # Store HTML content
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    file_path: Optional[str] = Field(default=None, max_length=500)  # PDF file path if exported

    transaction: Transaction = Relationship()


# Non-persistent schemas (for validation, forms, API requests/responses)
class StoreProfileCreate(SQLModel, table=False):
    nama_toko: str = Field(max_length=200)
    alamat: str = Field(max_length=500)
    telepon: str = Field(max_length=50)
    email: str = Field(max_length=255)
    npwp: str = Field(max_length=30)


class StoreProfileUpdate(SQLModel, table=False):
    nama_toko: Optional[str] = Field(default=None, max_length=200)
    alamat: Optional[str] = Field(default=None, max_length=500)
    telepon: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=255)
    npwp: Optional[str] = Field(default=None, max_length=30)


class TransactionCreate(SQLModel, table=False):
    transaction_id: str = Field(max_length=50)
    tanggal: date
    nama_sekolah: str = Field(max_length=300)
    alamat_sekolah: str = Field(max_length=500)
    nama_bendahara: str = Field(max_length=200)
    kurir: str = Field(max_length=200)
    catatan_tambahan: str = Field(default="", max_length=1000)
    ppn_enabled: bool = Field(default=False)
    pph22_enabled: bool = Field(default=False)
    pph23_enabled: bool = Field(default=False)
    nilai_jasa: Optional[Decimal] = Field(default=None, max_digits=15, decimal_places=2)
    jenis_jasa: Optional[JenisJasa] = Field(default=None)
    npwp_sekolah: Optional[str] = Field(default=None, max_length=30)
    store_profile_id: int


class TransactionUpdate(SQLModel, table=False):
    nama_sekolah: Optional[str] = Field(default=None, max_length=300)
    alamat_sekolah: Optional[str] = Field(default=None, max_length=500)
    nama_bendahara: Optional[str] = Field(default=None, max_length=200)
    kurir: Optional[str] = Field(default=None, max_length=200)
    catatan_tambahan: Optional[str] = Field(default=None, max_length=1000)
    ppn_enabled: Optional[bool] = Field(default=None)
    pph22_enabled: Optional[bool] = Field(default=None)
    pph23_enabled: Optional[bool] = Field(default=None)
    nilai_jasa: Optional[Decimal] = Field(default=None, max_digits=15, decimal_places=2)
    jenis_jasa: Optional[JenisJasa] = Field(default=None)
    npwp_sekolah: Optional[str] = Field(default=None, max_length=30)


class TransactionItemCreate(SQLModel, table=False):
    kode_barang: str = Field(max_length=100)
    nama_barang: str = Field(max_length=300)
    kuantitas: int = Field(gt=0)
    harga_satuan: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    diskon: Decimal = Field(default=Decimal("0"), max_digits=5, decimal_places=2)
    transaction_id: int


class TransactionItemUpdate(SQLModel, table=False):
    kode_barang: Optional[str] = Field(default=None, max_length=100)
    nama_barang: Optional[str] = Field(default=None, max_length=300)
    kuantitas: Optional[int] = Field(default=None, gt=0)
    harga_satuan: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    diskon: Optional[Decimal] = Field(default=None, max_digits=5, decimal_places=2)


class DocumentSettingsCreate(SQLModel, table=False):
    transaction_id: int
    tanggal_dokumen_override: Optional[date] = Field(default=None)
    kota_kabupaten: Optional[str] = Field(default=None, max_length=200)
    nama_kurir_ttd: Optional[str] = Field(default=None, max_length=200)
    nama_penerima_ttd: Optional[str] = Field(default=None, max_length=200)


class DocumentSettingsUpdate(SQLModel, table=False):
    tanggal_dokumen_override: Optional[date] = Field(default=None)
    kota_kabupaten: Optional[str] = Field(default=None, max_length=200)
    nama_kurir_ttd: Optional[str] = Field(default=None, max_length=200)
    nama_penerima_ttd: Optional[str] = Field(default=None, max_length=200)


class GeneratedDocumentCreate(SQLModel, table=False):
    transaction_id: int
    document_type: DocumentType
    document_html: str
    file_path: Optional[str] = Field(default=None, max_length=500)


# Response schemas for API
class TransactionSummary(SQLModel, table=False):
    id: int
    transaction_id: str
    tanggal: date
    nama_sekolah: str
    total_transaction: Decimal
    created_at: datetime

    @classmethod
    def from_transaction(cls, transaction: Transaction) -> "TransactionSummary":
        return cls(
            id=transaction.id or 0,
            transaction_id=transaction.transaction_id,
            tanggal=transaction.tanggal,
            nama_sekolah=transaction.nama_sekolah,
            total_transaction=transaction.total_transaction,
            created_at=transaction.created_at,
        )


class TransactionWithItems(SQLModel, table=False):
    transaction: Transaction
    items: List[TransactionItem]
    document_settings: Optional[DocumentSettings] = None

    @classmethod
    def from_db_transaction(
        cls,
        transaction: Transaction,
        items: List[TransactionItem],
        document_settings: Optional[DocumentSettings] = None,
    ) -> "TransactionWithItems":
        return cls(transaction=transaction, items=items, document_settings=document_settings)
